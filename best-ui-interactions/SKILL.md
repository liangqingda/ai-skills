---
name: best-ui-interactions
description: Build and debug React/CSS interactions and layout behavior, including nested clicks, hover hit areas, popovers, collapse, focus, stacking, providers and style overrides.
---

# UI Interactions

Diagnose interaction failures at their source. Check event ownership, hit areas, DOM and React boundaries, and the CSS cascade before adding a visual workaround.

## Clicks and overlays

- Give each action a clear owner. Prefer separate semantic controls over nested interactive elements. Where a row also handles clicks, prevent inner actions from triggering the row.
- Keep one source of truth for an overlay's open state and coordinate outside dismissal with its trigger. If the same pointer gesture closes and reopens it, capture the intended action on pointer down and account for keyboard activation too.
- Check clipping and stacking contexts before changing `z-index`. Use a Portal when the overlay needs to escape its ancestor, with a container appropriate to its modal and focus scope.
- Support keyboard activation, visible focus and Escape where appropriate. Restore focus to the trigger when closing a dialog or menu, and respect disabled states.

## Hit areas and alignment

- Match hover and click areas to the visual unit, including padding. Scope selectors to the intended children so sibling controls do not inherit unrelated states.
- Center icon and label as a group when the design calls for centered content. Use logical spacing properties where appropriate.
- Align spanning table headings against the full intended span. Check shared component options before adding local alignment rules.

## Collapse and motion

- Prefer the existing component's collapse behavior or a suitable CSS solution. Measure content height when the layout requires it, and account for content changes and overflow.
- Check both opening and closing, including interrupted transitions and reduced motion. Hidden tabs can suspend animation, so account for visibility when diagnosing timing.

## Providers and styles

- A context consumer must be rendered under the matching Provider. If it receives the default value, inspect the component tree and context identity.
- Check the rendered DOM and computed styles. CSS Modules transform local class names, so target library global classes through the supported global selector syntax or global stylesheet.
- Inspect inline styles, selector specificity and cascade order. Prefer component APIs, theme overrides or removing conflicting declarations. Use `!important` only when necessary and document why.
- When adding static backgrounds, borders or text colors, check whether they override hover, active and selected styles. Preserve needed base layers while restoring the intended state styles.

## Review

- Trace nested actions and overlay dismissal through pointer and keyboard input.
- Check hit areas, focus behavior, collapsed overflow and overlay placement.
- Verify provider ancestry and compare competing selectors. Use browser inspection only when permitted by project instructions.

Keep cross-project criteria here. Put page-specific paths, values and reproduction steps in the project's documentation.
