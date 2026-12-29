# Reference: Production UI/UX Code Recipes

Adapt these implementation blueprints whenever generating UI components so that professional UX behaviors work out of the box.

---

## Recipe 1: Geometry-Matched Table Skeleton Loader

Never render `"Loading..."` text. Match the exact columns and row heights of your table so Cumulative Layout Shift (CLS) is zero when data arrives.

```tsx
export function TableSkeleton({ rows = 6 }: { rows?: number }) {
  return (
    <div
      role="status"
      aria-busy="true"
      aria-label="Loading records"
      className="w-full overflow-hidden rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900"
    >
      {/* Header Skeleton */}
      <div className="grid grid-cols-12 gap-4 border-b border-zinc-200 dark:border-zinc-800 bg-zinc-50/80 dark:bg-zinc-900/50 px-4 py-3">
        <div className="col-span-1 h-4 w-4 rounded bg-zinc-200 dark:bg-zinc-800 animate-pulse" />
        <div className="col-span-4 h-4 w-28 rounded bg-zinc-200 dark:bg-zinc-800 animate-pulse" />
        <div className="col-span-3 h-4 w-20 rounded bg-zinc-200 dark:bg-zinc-800 animate-pulse" />
        <div className="col-span-2 h-4 w-16 rounded bg-zinc-200 dark:bg-zinc-800 animate-pulse justify-self-end" />
        <div className="col-span-2 h-4 w-12 rounded bg-zinc-200 dark:bg-zinc-800 animate-pulse justify-self-end" />
      </div>

      {/* Row Skeletons */}
      <div className="divide-y divide-zinc-200/70 dark:divide-zinc-800/70">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="grid grid-cols-12 items-center gap-4 px-4 py-3.5">
            <div className="col-span-1 h-4 w-4 rounded bg-zinc-200/80 dark:bg-zinc-800/80 animate-pulse" />
            <div className="col-span-4 flex items-center gap-3">
              <div className="h-8 w-8 rounded-full bg-zinc-200 dark:bg-zinc-800 animate-pulse shrink-0" />
              <div className="space-y-1.5 flex-1">
                <div className="h-3.5 w-3/4 rounded bg-zinc-200 dark:bg-zinc-800 animate-pulse" />
                <div className="h-2.5 w-1/2 rounded bg-zinc-100 dark:bg-zinc-800/60 animate-pulse" />
              </div>
            </div>
            <div className="col-span-3">
              <div className="h-5 w-20 rounded-full bg-zinc-200/70 dark:bg-zinc-800/70 animate-pulse" />
            </div>
            <div className="col-span-2 flex justify-end">
              <div className="h-3.5 w-16 rounded bg-zinc-200 dark:bg-zinc-800 animate-pulse" />
            </div>
            <div className="col-span-2 flex justify-end">
              <div className="h-6 w-6 rounded bg-zinc-200/60 dark:bg-zinc-800/60 animate-pulse" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

---

## Recipe 2: Determinate ETA Progress Loader (Batch Jobs / Uploads)

Provide clear visibility into multi-step operations with real-time throughput and estimated time remaining (ETA).

```tsx
import React, { useMemo } from "react";

interface EtaLoaderProps {
  taskName: string;
  currentStepLabel: string;
  processedItems: number;
  totalItems: number;
  startedAtMs: number;
  onCancel?: () => void;
}

export function EtaProgressCard({
  taskName,
  currentStepLabel,
  processedItems,
  totalItems,
  startedAtMs,
  onCancel,
}: EtaLoaderProps) {
  const percentage = totalItems > 0 ? Math.min(100, Math.round((processedItems / totalItems) * 100)) : 0;

  const etaText = useMemo(() => {
    if (processedItems <= 0 || processedItems >= totalItems) return "Finishing up...";
    const elapsedSec = (Date.now() - startedAtMs) / 1000;
    const ratePerSec = processedItems / Math.max(elapsedSec, 0.5);
    const remainingSec = Math.ceil((totalItems - processedItems) / ratePerSec);
    if (remainingSec < 60) return `~${remainingSec}s remaining`;
    const mins = Math.floor(remainingSec / 60);
    const secs = remainingSec % 60;
    return `~${mins}m ${secs}s remaining`;
  }, [processedItems, totalItems, startedAtMs]);

  return (
    <div className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 p-4 shadow-sm">
      <div className="flex items-center justify-between gap-4 mb-2">
        <div>
          <h4 className="text-sm font-medium text-zinc-900 dark:text-zinc-100">{taskName}</h4>
          <p className="text-xs text-zinc-500 dark:text-zinc-400">{currentStepLabel}</p>
        </div>
        <div className="text-right tabular-nums">
          <span className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">{percentage}%</span>
          <p className="text-xs text-zinc-500 dark:text-zinc-400">{etaText}</p>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-800">
        <div
          className="h-full bg-indigo-600 dark:bg-indigo-500 transition-all duration-200 ease-out"
          style={{ width: `${percentage}%` }}
        />
      </div>

      <div className="mt-2.5 flex items-center justify-between text-xs text-zinc-500 dark:text-zinc-400 tabular-nums">
        <span>
          {processedItems.toLocaleString()} of {totalItems.toLocaleString()} items processed
        </span>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="font-medium text-zinc-600 hover:text-red-600 dark:text-zinc-400 dark:hover:text-red-400 transition-colors"
          >
            Cancel
          </button>
        )}
      </div>
    </div>
  );
}
```

---

## Recipe 3: Keyboard Navigation Hook (`J`/`K`, Arrows, `Cmd+K`, `/` Search)

Attach this hook to list/table views so power users can navigate without touching the mouse.

```tsx
import { useEffect, useState } from "react";

interface UseKeyboardListNavOptions<T> {
  items: T[];
  onSelect?: (item: T) => void;
  onToggleCheck?: (item: T) => void;
  onOpenCommandPalette?: () => void;
  searchInputRef?: React.RefObject<HTMLInputElement | null>;
}

export function useKeyboardListNav<T>({
  items,
  onSelect,
  onToggleCheck,
  onOpenCommandPalette,
  searchInputRef,
}: UseKeyboardListNavOptions<T>) {
  const [activeIndex, setActiveIndex] = useState<number>(-1);

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      const target = e.target as HTMLElement;
      const isTyping =
        target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.isContentEditable;

      // Global Command Palette: Cmd+K or Ctrl+K
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        onOpenCommandPalette?.();
        return;
      }

      if (isTyping) {
        if (e.key === "Escape") target.blur();
        return;
      }

      switch (e.key) {
        case "/":
          e.preventDefault();
          searchInputRef?.current?.focus();
          break;
        case "j":
        case "ArrowDown":
          e.preventDefault();
          setActiveIndex((prev) => (items.length === 0 ? -1 : Math.min(items.length - 1, prev + 1)));
          break;
        case "k":
        case "ArrowUp":
          e.preventDefault();
          setActiveIndex((prev) => (items.length === 0 ? -1 : Math.max(0, prev - 1)));
          break;
        case "Enter":
          if (activeIndex >= 0 && activeIndex < items.length) {
            e.preventDefault();
            onSelect?.(items[activeIndex]);
          }
          break;
        case "x":
        case " ":
          if (activeIndex >= 0 && activeIndex < items.length) {
            e.preventDefault();
            onToggleCheck?.(items[activeIndex]);
          }
          break;
        case "Escape":
          setActiveIndex(-1);
          break;
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [items, activeIndex, onSelect, onToggleCheck, onOpenCommandPalette, searchInputRef]);

  return { activeIndex, setActiveIndex };
}
```

---

## Recipe 4: Optimistic UI Mutation + Reversible "Undo" Toast

Instead of interrupting users with `window.confirm()`, mutate local state immediately and provide a 5-second Undo escape hatch.

```tsx
import { useState, useRef } from "react";

interface Item {
  id: string;
  name: string;
}

export function useOptimisticDelete(
  initialItems: Item[],
  apiDelete: (id: string) => Promise<void>
) {
  const [items, setItems] = useState<Item[]>(initialItems);
  const [undoBanner, setUndoBanner] = useState<{ item: Item; index: number } | null>(null);
  const timeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  function deleteItemOptimistically(id: string) {
    const index = items.findIndex((i) => i.id === id);
    if (index === -1) return;
    const removed = items[index];

    // 1. Immediately update UI (0ms perceived latency)
    setItems((prev) => prev.filter((i) => i.id !== id));
    setUndoBanner({ item: removed, index });

    // 2. Schedule network commit after Undo window expires
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    timeoutRef.current = setTimeout(async () => {
      setUndoBanner(null);
      try {
        await apiDelete(id);
      } catch {
        // 3. Rollback on server error
        setItems((prev) => {
          const copy = [...prev];
          copy.splice(index, 0, removed);
          return copy;
        });
      }
    }, 5000);
  }

  function handleUndo() {
    if (!undoBanner) return;
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    const { item, index } = undoBanner;
    setItems((prev) => {
      const copy = [...prev];
      copy.splice(index, 0, item);
      return copy;
    });
    setUndoBanner(null);
  }

  return { items, deleteItemOptimistically, undoBanner, handleUndo };
}
```

---

## Recipe 5: Full-Featured Pagination Footer + Bulk Selection Floating Bar

```tsx
interface PaginationBarProps {
  page: number;
  pageSize: number;
  totalItems: number;
  onPageChange: (page: number) => void;
  onPageSizeChange: (size: number) => void;
}

export function PaginationFooter({
  page,
  pageSize,
  totalItems,
  onPageChange,
  onPageSizeChange,
}: PaginationBarProps) {
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const startItem = totalItems === 0 ? 0 : (page - 1) * pageSize + 1;
  const endItem = Math.min(totalItems, page * pageSize);

  return (
    <div className="flex flex-wrap items-center justify-between gap-4 border-t border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 px-4 py-3 text-xs text-zinc-600 dark:text-zinc-400">
      <div className="flex items-center gap-4 tabular-nums">
        <span>
          Showing <strong className="font-medium text-zinc-900 dark:text-zinc-100">{startItem}</strong> to{" "}
          <strong className="font-medium text-zinc-900 dark:text-zinc-100">{endItem}</strong> of{" "}
          <strong className="font-medium text-zinc-900 dark:text-zinc-100">{totalItems.toLocaleString()}</strong>
        </span>

        <label className="flex items-center gap-1.5">
          <span>Rows:</span>
          <select
            value={pageSize}
            onChange={(e) => onPageSizeChange(Number(e.target.value))}
            className="rounded border border-zinc-200 dark:border-zinc-700 bg-transparent px-2 py-1 text-zinc-900 dark:text-zinc-100 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            {[10, 25, 50, 100].map((size) => (
              <option key={size} value={size}>
                {size}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="flex items-center gap-1.5 tabular-nums">
        <button
          type="button"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          className="rounded border border-zinc-200 dark:border-zinc-700 px-2.5 py-1 font-medium text-zinc-700 dark:text-zinc-200 hover:bg-zinc-50 dark:hover:bg-zinc-800 disabled:opacity-40 disabled:pointer-events-none"
        >
          Previous
        </button>
        <span className="px-2">
          Page <strong className="text-zinc-900 dark:text-zinc-100">{page}</strong> of {totalPages}
        </span>
        <button
          type="button"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          className="rounded border border-zinc-200 dark:border-zinc-700 px-2.5 py-1 font-medium text-zinc-700 dark:text-zinc-200 hover:bg-zinc-50 dark:hover:bg-zinc-800 disabled:opacity-40 disabled:pointer-events-none"
        >
          Next
        </button>
      </div>
    </div>
  );
}
```

---

## Recipe 6: Copy-to-Clipboard Micro-Feedback Button

```tsx
import { useState } from "react";

export function CopyButton({ value, label = "Copy" }: { value: string; label?: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    await navigator.clipboard.writeText(value);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <button
      type="button"
      onClick={handleCopy}
      aria-label={copied ? "Copied to clipboard" : label}
      className="inline-flex items-center gap-1.5 rounded-md border border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900 px-2 py-1 text-xs font-medium text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800 transition-colors"
    >
      {copied ? (
        <span className="text-emerald-600 dark:text-emerald-400 font-medium">✓ Copied</span>
      ) : (
        <span>{label}</span>
      )}
    </button>
  );
}
```
