# Display modes in Claude

Anthropic's page, [Show your MCP App in the side panel or full screen](https://claude.com/docs/connectors/building/mcp-apps/display-modes.md), holds the current dimensions and availability. This page holds how to use them without the traps.

## What Claude offers

- The modes Claude offers are `inline` and `fullscreen`. The protocol defines a third, picture-in-picture, which Claude does not offer. Any other string in the declared modes makes the connection fail.
- **The side panel reports itself as `fullscreen`.** It opens at about half the chat width, the user can resize it down to a narrow strip, and an inset keeps your content clear of the edge beside the conversation. Not every organisation or conversation has it; where it is absent a fullscreen request opens full screen. Lay out by the container's reported size.
- Declare the modes the app supports in the constructor's options. If the app works inline too, list both. An app that lists only `fullscreen` renders as a card.
- `preferredDisplayMode` is a Claude extension, not part of the specification or the SDK's types: it is tried once, opens the side panel and never true fullscreen, and may be ignored. Do not build a design that needs it.

## Requesting a mode

- Offer your own button, show it only when the host's available modes include fullscreen and the current mode is not fullscreen, and call the request directly inside the click or key handler. Without a recent user gesture and focus the request is refused, and a refusal resolves (it does not reject) with the current mode, so compare the returned mode to the one you asked for. Do not cancel `mousedown` on the button.
- Never request a mode on load or on a timer.
- Entry-point apps (opened from the Artifacts page) should include fullscreen: on the web Claude opens them full screen only when supported. See Skill(authoring-kit:building-mcp-apps).

## Layout

- Re-run layout on every host-context change, not once at start.
- Apply the safe-area insets as padding on the root, and as scroll padding for a borderless carousel.
- Keep the app working with the side panel absent.
