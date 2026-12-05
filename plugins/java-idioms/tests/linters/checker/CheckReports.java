import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.TreeSet;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.parsers.ParserConfigurationException;
import org.w3c.dom.Document;
import org.w3c.dom.Element;
import org.w3c.dom.Node;
import org.w3c.dom.NodeList;
import org.xml.sax.SAXException;

/// Compares the reports written by javac, Error Prone, PMD, Checkstyle and SpotBugs with
/// `expected.tsv` and exits non-zero on any difference.
///
/// Run by `mvn verify` (exec-maven-plugin) as
/// `java checker/CheckReports.java <project-dir> [<build-dir>]`; the build directory
/// defaults to `<project-dir>/target`.
///
/// Adapted from the research linter harness. The tools run the plugin's shipped
/// configurations in `checks/`; see `pom.xml`.
///
/// What counts as a failure:
///
/// - a row in `expected.tsv` whose answer (fires yes/no, and the message substring when one
///   is given) differs from the reports;
/// - a fixture file that shows no canary finding from a tool, unless `expected.tsv` says
///   that tool's canary does not fire on that file (a tool that skipped a file says nothing,
///   so its silence about the rule under test would prove nothing);
/// - a javac `-Xlint` warning that `expected.tsv` does not list (javac is checked exactly,
///   the other tools row by row);
/// - a `no` row with no `yes` row for the same tool and rule (a negative with no positive
///   control passes for a misspelt rule name or a rule that is not configured);
/// - a tool processing error that `expected.tsv` does not list, or a missing report.
public final class CheckReports {

    /// One finding from one tool's report. `fixture` is the path under `src/main/java/fixtures/`
    /// without `.java`, for example `q03/NeverClosed`.
    record Finding(String tool, String rule, String fixture, int line, String message) {
    }

    /// One row of `expected.tsv`.
    record Expectation(int lineNo, String tool, String rule, String fixture, boolean fires,
                       Optional<String> messageContains) {
    }

    /// The canary rule each tool must report on every fixture file.
    /// Every one is a rule the shipped configurations switch on (Error Prone's and
    /// SpotBugs' are on by default). The probe run is not checked for a canary: it parses
    /// with the same Checkstyle as the shipped run, whose canary proves the file parsed.
    static final Map<String, String> CANARIES = Map.of(
            "errorprone", "DeadException",
            "pmd", "StringInstantiation",
            "checkstyle", "MethodName",
            "spotbugs", "DM_STRING_CTOR");

    static final String PROCESSING_ERROR = "ProcessingError";

    private CheckReports() {
    }

    public static void main(String[] args) throws Exception {
        Path project = Path.of(args.length > 0 ? args[0] : ".").toAbsolutePath().normalize();
        Path target = args.length > 1 ? Path.of(args[1]).toAbsolutePath().normalize() : project.resolve("target");
        Path reports = target.resolve("reports");

        List<String> problems = new ArrayList<>();
        List<Finding> findings = new ArrayList<>();
        findings.addAll(parseJavacLog(readOrComplain(target.resolve("javac.txt"), problems)));
        findings.addAll(parsePmd("pmd", readXml(reports.resolve("pmd/pmd.xml"), problems), problems));
        findings.addAll(parseCheckstyle("checkstyle", readXml(reports.resolve("checkstyle.xml"), problems)));
        findings.addAll(parseCheckstyle("checkstyle-probe", readXml(reports.resolve("checkstyle-probe.xml"), problems)));
        Set<String> fixtures = listFixtures(project.resolve("src/main/java/fixtures"));
        findings.addAll(parseSpotBugs(readXml(reports.resolve("spotbugs/spotbugsXml.xml"), problems), fixtures, problems));

        List<Expectation> expected = parseExpected(Files.readAllLines(project.resolve("expected.tsv")));

        List<String> results = new ArrayList<>();
        problems.addAll(checkRows(expected, findings, fixtures, results));
        problems.addAll(checkCanaries(expected, findings, fixtures));
        problems.addAll(checkJavacExact(expected, findings));
        problems.addAll(checkPositiveControls(expected));
        problems.addAll(checkProcessingErrors(expected, findings));

        writeObserved(reports.resolve("observed.tsv"), findings);
        results.forEach(System.out::println);
        System.out.printf("%nchecked %d rows over %d fixture files; findings written to %s%n",
                expected.size(), fixtures.size(), reports.resolve("observed.tsv"));
        if (problems.isEmpty()) {
            System.out.println("LINTER TESTS OK: every tool behaved as expected.tsv says");
            return;
        }
        System.out.println();
        problems.forEach(p -> System.out.println("FAIL " + p));
        System.out.printf("%nLINTER TESTS FAILED: %d difference(s) from expected.tsv%n", problems.size());
        System.exit(1);
    }

    // ---- comparison (pure) ----

    static List<String> checkRows(List<Expectation> expected, List<Finding> findings,
                                  Set<String> fixtures, List<String> results) {
        List<String> problems = new ArrayList<>();
        for (Expectation e : expected) {
            if (!fixtures.contains(e.fixture())) {
                problems.add("expected.tsv:%d names fixture %s, which does not exist".formatted(e.lineNo(), e.fixture()));
                continue;
            }
            List<Finding> hits = findings.stream()
                    .filter(f -> f.tool().equals(e.tool()) && f.rule().equals(e.rule()) && f.fixture().equals(e.fixture()))
                    .toList();
            boolean fires = !hits.isEmpty();
            boolean ok = fires == e.fires();
            String detail = "";
            if (ok && e.fires() && e.messageContains().isPresent()) {
                String needle = e.messageContains().get();
                ok = hits.stream().anyMatch(f -> f.message().toLowerCase(Locale.ROOT).contains(needle.toLowerCase(Locale.ROOT)));
                if (!ok) {
                    detail = " (message lacks \"%s\": %s)".formatted(needle, hits.getFirst().message());
                }
            }
            String evidence = fires ? " | line %d: %s".formatted(hits.getFirst().line(), hits.getFirst().message()) : "";
            String row = "%-4s %-14s %-36s %-34s expected %-3s got %-3s%s".formatted(
                    ok ? "ok" : "FAIL", e.tool(), e.rule(), e.fixture(), yesNo(e.fires()), yesNo(fires), evidence);
            results.add(row);
            if (!ok) {
                problems.add("expected.tsv:%d %s %s on %s: expected %s, got %s%s".formatted(
                        e.lineNo(), e.tool(), e.rule(), e.fixture(), yesNo(e.fires()), yesNo(fires), detail));
            }
        }
        return problems;
    }

    static List<String> checkCanaries(List<Expectation> expected, List<Finding> findings, Set<String> fixtures) {
        List<String> problems = new ArrayList<>();
        for (var canary : new java.util.TreeMap<>(CANARIES).entrySet()) {
            String tool = canary.getKey();
            String rule = canary.getValue();
            for (String fixture : fixtures) {
                boolean declared = expected.stream().anyMatch(e -> e.tool().equals(tool) && e.rule().equals(rule) && e.fixture().equals(fixture));
                if (declared) {
                    continue; // checkRows already holds this file to its declared answer
                }
                boolean seen = findings.stream().anyMatch(f -> f.tool().equals(tool) && f.rule().equals(rule) && f.fixture().equals(fixture));
                if (!seen) {
                    problems.add("%s did not report its canary %s on %s: the file was not analysed, so its silence there proves nothing"
                            .formatted(tool, rule, fixture));
                }
            }
        }
        return problems;
    }

    static List<String> checkJavacExact(List<Expectation> expected, List<Finding> findings) {
        Set<String> listed = expected.stream()
                .filter(e -> e.tool().equals("javac") && e.fires())
                .map(e -> e.rule() + " " + e.fixture())
                .collect(Collectors.toSet());
        return findings.stream()
                .filter(f -> f.tool().equals("javac"))
                .filter(f -> !listed.contains(f.rule() + " " + f.fixture()))
                .map(f -> "javac warned [%s] on %s line %d, which expected.tsv does not list: %s"
                        .formatted(f.rule(), f.fixture(), f.line(), f.message()))
                .distinct()
                .toList();
    }

    /// A `no` row needs a `yes` row for the same rule from the same tool family, where the
    /// family is the tool name up to its first `-` (so `checkstyle-probe`, which runs a
    /// probe configuration, can lean on a `checkstyle` row to prove the rule name is real).
    static List<String> checkPositiveControls(List<Expectation> expected) {
        Set<String> positives = expected.stream().filter(Expectation::fires)
                .map(e -> family(e.tool()) + " " + e.rule()).collect(Collectors.toSet());
        return expected.stream()
                .filter(e -> !e.fires() && !e.rule().equals(PROCESSING_ERROR))
                .filter(e -> !positives.contains(family(e.tool()) + " " + e.rule()))
                .map(e -> "expected.tsv:%d %s %s has a 'no' row but no 'yes' row anywhere, so a misspelt or unconfigured rule would pass"
                        .formatted(e.lineNo(), e.tool(), e.rule()))
                .toList();
    }

    static List<String> checkProcessingErrors(List<Expectation> expected, List<Finding> findings) {
        return findings.stream()
                .filter(f -> f.rule().equals(PROCESSING_ERROR))
                .filter(f -> expected.stream().noneMatch(e -> e.fires() && e.tool().equals(f.tool())
                        && e.rule().equals(PROCESSING_ERROR) && e.fixture().equals(f.fixture())))
                .map(f -> "%s could not process %s: %s".formatted(f.tool(), f.fixture(), firstLine(f.message())))
                .toList();
    }

    // ---- parsing (pure apart from reading the given text or DOM) ----

    static final Pattern JAVAC_LINE = Pattern.compile("^(.+\\.java):(\\d+): (warning|error): (?:\\[([^\\]]+)\\] )?(.*)$");

    /// javac and Error Prone share one log. A bracketed key that starts with a lower-case
    /// letter is a javac `-Xlint` category; one that starts with a capital is an Error Prone
    /// check name. A diagnostic with no key is recorded under the rule `untagged-warning` or
    /// `untagged-error`.
    static List<Finding> parseJavacLog(List<String> lines) {
        List<Finding> out = new ArrayList<>();
        for (String line : lines) {
            Matcher m = JAVAC_LINE.matcher(line);
            if (!m.matches()) {
                continue;
            }
            String fixture = fixtureOf(m.group(1));
            if (fixture == null) {
                continue;
            }
            String key = m.group(4);
            int lineNo = Integer.parseInt(m.group(2));
            if (key == null) {
                out.add(new Finding("javac", "untagged-" + m.group(3), fixture, lineNo, m.group(5)));
            } else if (Character.isLowerCase(key.charAt(0))) {
                out.add(new Finding("javac", key, fixture, lineNo, m.group(5)));
            } else {
                out.add(new Finding("errorprone", key, fixture, lineNo, m.group(5)));
            }
        }
        return out;
    }

    static List<Finding> parsePmd(String tool, Optional<Document> doc, List<String> problems) {
        if (doc.isEmpty()) {
            return List.of();
        }
        List<Finding> out = new ArrayList<>();
        for (Element file : elements(doc.get(), "file")) {
            String fixture = fixtureOf(file.getAttribute("name"));
            for (Element v : elements(file, "violation")) {
                out.add(new Finding(tool, v.getAttribute("rule"), fixture,
                        Integer.parseInt(v.getAttribute("beginline")), v.getTextContent().strip()));
            }
        }
        for (Element err : elements(doc.get(), "error")) {
            out.add(new Finding(tool, PROCESSING_ERROR, fixtureOf(err.getAttribute("filename")), 0, err.getAttribute("msg")));
        }
        for (Element err : elements(doc.get(), "configerror")) {
            problems.add("%s configuration error for rule %s: %s".formatted(tool, err.getAttribute("rule"), err.getAttribute("msg")));
        }
        return out;
    }

    static List<Finding> parseCheckstyle(String tool, Optional<Document> doc) {
        if (doc.isEmpty()) {
            return List.of();
        }
        List<Finding> out = new ArrayList<>();
        for (Element file : elements(doc.get(), "file")) {
            String fixture = fixtureOf(file.getAttribute("name"));
            for (Element e : elements(file, "error")) {
                String source = e.getAttribute("source");
                String rule = source.substring(source.lastIndexOf('.') + 1).replaceFirst("Check$", "");
                out.add(new Finding(tool, rule, fixture, Integer.parseInt(e.getAttribute("line")), e.getAttribute("message")));
            }
            for (Element e : elements(file, "exception")) {
                out.add(new Finding(tool, PROCESSING_ERROR, fixture, 0, e.getTextContent().strip()));
            }
        }
        return out;
    }

    /// SpotBugs reports a class in the unnamed package (a JEP 512 compact source file) with a
    /// bare file name, so such a name is matched to the one fixture file that has it.
    static List<Finding> parseSpotBugs(Optional<Document> doc, Set<String> fixtures, List<String> problems) {
        if (doc.isEmpty()) {
            return List.of();
        }
        List<Finding> out = new ArrayList<>();
        for (Element bug : elements(doc.get(), "BugInstance")) {
            Element where = directChild(bug, "SourceLine")
                    .or(() -> directChild(bug, "Class").flatMap(c -> directChild(c, "SourceLine")))
                    .orElseThrow();
            String sourcepath = where.getAttribute("sourcepath");
            String fixture = sourcepath.contains("/") ? fixtureOf(sourcepath) : fixtures.stream()
                    .filter(f -> (f + ".java").endsWith("/" + sourcepath)).findFirst().orElse(sourcepath);
            String start = where.getAttribute("start");
            String message = directChild(bug, "LongMessage").map(Node::getTextContent).orElse(bug.getAttribute("type"));
            out.add(new Finding("spotbugs", bug.getAttribute("type"), fixture, start.isEmpty() ? 0 : Integer.parseInt(start), message));
        }
        for (Element errors : elements(doc.get(), "Errors")) {
            if (!errors.getAttribute("errors").equals("0") || !errors.getAttribute("missingClasses").equals("0")) {
                problems.add("spotbugs reported analysis errors: errors=%s missingClasses=%s (see %s)"
                        .formatted(errors.getAttribute("errors"), errors.getAttribute("missingClasses"), "target/reports/spotbugs/spotbugsXml.xml"));
            }
        }
        return out;
    }

    /// Parses `expected.tsv`: tab-separated `tool rule fixture fires [message-substring]`,
    /// where fires is `yes` or `no`. Blank lines and lines starting with `#` are ignored.
    static List<Expectation> parseExpected(List<String> lines) {
        List<Expectation> out = new ArrayList<>();
        Set<String> seen = new LinkedHashSet<>();
        for (int i = 0; i < lines.size(); i++) {
            String line = lines.get(i);
            if (line.isBlank() || line.startsWith("#")) {
                continue;
            }
            String[] cols = line.split("\t");
            if (cols.length < 4 || cols.length > 5 || !(cols[3].equals("yes") || cols[3].equals("no"))) {
                throw new IllegalArgumentException("expected.tsv:%d: want 'tool<TAB>rule<TAB>fixture<TAB>yes|no[<TAB>message]', got: %s".formatted(i + 1, line));
            }
            if (!seen.add(cols[0] + " " + cols[1] + " " + cols[2])) {
                throw new IllegalArgumentException("expected.tsv:%d: duplicate row for %s %s %s".formatted(i + 1, cols[0], cols[1], cols[2]));
            }
            out.add(new Expectation(i + 1, cols[0], cols[1], cols[2], cols[3].equals("yes"),
                    cols.length == 5 ? Optional.of(cols[4]) : Optional.empty()));
        }
        return out;
    }

    static String fixtureOf(String path) {
        String p = path.replace('\\', '/');
        int at = p.lastIndexOf("fixtures/");
        if (at < 0 || !p.endsWith(".java")) {
            return null;
        }
        return p.substring(at + "fixtures/".length(), p.length() - ".java".length());
    }

    static String family(String tool) {
        int dash = tool.indexOf('-');
        return dash < 0 ? tool : tool.substring(0, dash);
    }

    static String yesNo(boolean b) {
        return b ? "yes" : "no";
    }

    static String firstLine(String s) {
        int nl = s.indexOf('\n');
        return nl < 0 ? s : s.substring(0, nl);
    }

    // ---- I/O ----

    static List<String> readOrComplain(Path p, List<String> problems) throws IOException {
        if (!Files.exists(p)) {
            problems.add("missing report " + p);
            return List.of();
        }
        return Files.readAllLines(p);
    }

    static Optional<Document> readXml(Path p, List<String> problems) throws ParserConfigurationException, IOException, SAXException {
        if (!Files.exists(p)) {
            problems.add("missing report " + p);
            return Optional.empty();
        }
        DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
        f.setFeature("http://apache.org/xml/features/nonvalidating/load-external-dtd", false);
        f.setExpandEntityReferences(false);
        return Optional.of(f.newDocumentBuilder().parse(p.toFile()));
    }

    static Set<String> listFixtures(Path root) throws IOException {
        try (Stream<Path> files = Files.walk(root)) {
            return files.filter(p -> p.toString().endsWith(".java"))
                    .map(p -> fixtureOf(p.toString()))
                    .collect(Collectors.toCollection(TreeSet::new));
        }
    }

    static void writeObserved(Path out, List<Finding> findings) {
        List<String> lines = new ArrayList<>();
        lines.add("# every finding the checker read, sorted: tool, rule, fixture, line, message");
        findings.stream()
                .sorted(Comparator.comparing(Finding::tool).thenComparing(Finding::fixture).thenComparing(Finding::rule).thenComparingInt(Finding::line))
                .map(f -> String.join("\t", f.tool(), f.rule(), f.fixture(), Integer.toString(f.line()), firstLine(f.message()).strip()))
                .distinct()
                .forEach(lines::add);
        try {
            Files.createDirectories(out.getParent());
            Files.write(out, lines);
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    static List<Element> elements(Node root, String tag) {
        NodeList nodes = root instanceof Document d ? d.getElementsByTagName(tag) : ((Element) root).getElementsByTagName(tag);
        List<Element> out = new ArrayList<>(nodes.getLength());
        for (int i = 0; i < nodes.getLength(); i++) {
            out.add((Element) nodes.item(i));
        }
        return out;
    }

    static Optional<Element> directChild(Element parent, String tag) {
        for (Node n = parent.getFirstChild(); n != null; n = n.getNextSibling()) {
            if (n instanceof Element e && e.getTagName().equals(tag)) {
                return Optional.of(e);
            }
        }
        return Optional.empty();
    }
}
