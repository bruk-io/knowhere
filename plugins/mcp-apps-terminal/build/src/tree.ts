// Turns a live DOM into the plain tree the mod draws with terminal elements.
// It reads the DOM and returns data: no pipes, no protocol.

import type { TreeNode } from '../../types'

const SKIPPED = new Set(['SCRIPT', 'STYLE', 'TEMPLATE', 'NOSCRIPT', 'HEAD', 'META', 'LINK', 'TITLE'])
const INLINE = new Set([
  'SPAN', 'B', 'STRONG', 'I', 'EM', 'SMALL', 'CODE', 'KBD', 'ABBR', 'MARK', 'SUB', 'SUP', 'TIME', 'U', 'S', 'BR',
])
const HEADINGS = new Set(['H1', 'H2', 'H3', 'H4', 'H5', 'H6'])
const GRAPHICS = new Set(['CANVAS', 'SVG', 'VIDEO', 'IFRAME'])
const TEXT_INPUTS = new Set(['', 'text', 'search', 'email', 'url', 'tel', 'number', 'password'])

const collapse = (text: string | null) => (text ?? '').replace(/\s+/g, ' ').trim()

// Gives each interactive element an id that holds across snapshots, so a press
// on the card finds the same element again.
export const makeIds = () => {
  const ids = new WeakMap<Element, string>()
  const elements = new Map<string, Element>()
  let next = 0
  return {
    idOf: (element: Element) => {
      const known = ids.get(element)
      if (known) return known
      const id = `e${(next += 1)}`
      ids.set(element, id)
      elements.set(id, element)
      return id
    },
    elementOf: (id: string) => elements.get(id),
  }
}

type Ids = ReturnType<typeof makeIds>

const isHidden = (element: Element, view: Window) =>
  (element as HTMLElement).hidden || view.getComputedStyle(element).display === 'none'

const isRow = (element: Element, view: Window) => {
  const style = view.getComputedStyle(element)
  return /flex/.test(style.display) && !style.flexDirection.startsWith('column')
}

const labelFor = (element: Element) => {
  const aria = element.getAttribute('aria-label')
  if (aria) return aria
  const id = element.getAttribute('id')
  const label = id ? element.ownerDocument.querySelector(`label[for="${id}"]`) : null
  return label ? collapse(label.textContent) : undefined
}

const isButton = (element: Element) =>
  element.tagName === 'BUTTON' ||
  element.getAttribute('role') === 'button' ||
  (element.tagName === 'INPUT' && ['button', 'submit', 'reset'].includes((element as HTMLInputElement).type))

const isInlineOnly = (element: Element): boolean =>
  Array.from(element.childNodes).every(child =>
    child.nodeType === 3 ||
    (child.nodeType === 1 && INLINE.has((child as Element).tagName) && isInlineOnly(child as Element)),
  )

const element = (node: Element, view: Window, ids: Ids): TreeNode[] => {
  const tag = node.tagName
  if (SKIPPED.has(tag) || isHidden(node, view)) return []

  if (isButton(node)) {
    const label = collapse(node.textContent) || (node as HTMLInputElement).value || 'Button'
    return [{ kind: 'button', id: ids.idOf(node), label }]
  }
  if (tag === 'A' && node.getAttribute('href')) {
    return [{ kind: 'link', href: (node as HTMLAnchorElement).href, label: collapse(node.textContent) }]
  }
  if (tag === 'TEXTAREA' || (tag === 'INPUT' && TEXT_INPUTS.has((node as HTMLInputElement).type))) {
    const input = node as HTMLInputElement
    return [{
      kind: 'input',
      id: ids.idOf(node),
      label: labelFor(node),
      placeholder: input.placeholder || undefined,
      value: input.value,
    }]
  }
  if (tag === 'INPUT' && ['checkbox', 'radio'].includes((node as HTMLInputElement).type)) {
    const mark = (node as HTMLInputElement).checked ? '[x]' : '[ ]'
    return [{ kind: 'button', id: ids.idOf(node), label: `${mark} ${labelFor(node) ?? ''}`.trim() }]
  }
  if (tag === 'LABEL' && node.getAttribute('for')) return []
  if (HEADINGS.has(tag)) {
    const text = collapse(node.textContent)
    return text ? [{ kind: 'text', text, isBold: true }] : []
  }
  if (tag === 'PRE') return [{ kind: 'code', text: node.textContent ?? '' }]
  if (tag === 'IMG') return [{ kind: 'text', text: `[image: ${node.getAttribute('alt') || 'no description'}]`, isDim: true }]
  if (GRAPHICS.has(tag)) return [{ kind: 'text', text: `[${tag.toLowerCase()} not shown]`, isDim: true }]
  if (tag === 'TR') {
    const cells = Array.from(node.children).map(cell => collapse(cell.textContent))
    return [{ kind: 'text', text: cells.join(' | ') }]
  }
  if (isInlineOnly(node)) {
    const text = collapse(node.textContent)
    return text ? [{ kind: 'text', text }] : []
  }

  const children = Array.from(node.childNodes).flatMap(child => walk(child, view, ids))
  if (children.length === 0) return []
  if (children.length === 1) return children
  return [{ kind: 'box', isRow: isRow(node, view), children }]
}

const walk = (node: Node, view: Window, ids: Ids): TreeNode[] => {
  if (node.nodeType === 3) {
    const text = collapse(node.textContent)
    return text ? [{ kind: 'text', text }] : []
  }
  return node.nodeType === 1 ? element(node as Element, view, ids) : []
}

export const snapshot = (document: Document, ids: Ids): TreeNode => {
  const view = document.defaultView!
  const children = walk(document.body, view, ids)
  return children.length === 1 && children[0].kind === 'box'
    ? children[0]
    : { kind: 'box', isRow: false, children }
}
