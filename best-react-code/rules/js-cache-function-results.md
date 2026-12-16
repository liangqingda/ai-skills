---
title: Cache Expensive Computations Selectively
impact: MEDIUM
impactDescription: avoids measured redundant computation
tags: javascript, cache, memoization, performance
---

## Cache Expensive Computations Selectively

Cache only when repeated computation is a measured cost. Define a complete key, invalidation policy, capacity and lifetime. Prefer component-scoped memoization for component-local work. Avoid unbounded module-level maps and caching sensitive state without invalidation.

**Incorrect (unbounded cache):**

```typescript
const cache = new Map<string, string>()
```

**Correct (component-local expensive calculation):**

```tsx
function Report({ items }: Props) {
  const report = useMemo(() => calculateReport(items), [items])
  return <ReportView report={report} />
}
```

Reference: [useMemo](https://react.dev/reference/react/useMemo)
