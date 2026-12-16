---
title: Use Activity for State Preservation When Appropriate
impact: MEDIUM
impactDescription: preserves state and DOM
tags: rendering, activity, visibility
---

## Use Activity for State Preservation When Appropriate

When supported by the installed React version, consider Activity for UI whose state and DOM should survive hiding. Hidden children have their Effects cleaned up and recreated when shown. Measure resource costs for large retained trees.

**Usage:**

```tsx
import { Activity } from 'react'

function Panel({ isOpen }: Props) {
  return (
    <Activity mode={isOpen ? 'visible' : 'hidden'}>
      <ExpensivePanel />
    </Activity>
  )
}
```

Reference: [Activity](https://react.dev/reference/react/Activity)
