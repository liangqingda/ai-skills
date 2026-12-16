---
title: Use Transitions for Non-Urgent Updates
impact: LOW
impactDescription: keeps urgent interactions responsive
tags: rendering, transitions, useTransition
---

## Use Transitions for Non-Urgent Updates

Use a transition for non-urgent state updates that may render expensive UI. Keep controlled input updates urgent. Pending state tracks the transition, and requests still need error and race handling.

**Usage:**

```tsx
function Tabs() {
  const [tab, setTab] = useState('overview')
  const [isPending, startTransition] = useTransition()

  function selectTab(nextTab: string) {
    startTransition(() => setTab(nextTab))
  }

  return <TabView tab={tab} pending={isPending} onSelect={selectTab} />
}
```

Reference: [useTransition](https://react.dev/reference/react/useTransition)
