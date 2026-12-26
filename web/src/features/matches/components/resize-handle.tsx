'use client';

import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type RefObject } from 'react';

import { cn } from '@/shared/lib/utils';

import { clampWidth, MIN_LIST, rememberWidth, showWidth } from '../lib/list-width';

const STEP = 24;
const ACTIVE = 'group-hover:bg-brand group-focus-visible:bg-brand group-focus-visible:opacity-100 group-active:bg-brand group-active:opacity-100';

/** The edge between the list and the open job: drag it, or use the arrow keys. A double click brings back the usual width. */
export function ResizeHandle({ list }: { list: RefObject<HTMLDivElement | null> }) {
  const [size, setSize] = useState({ now: MIN_LIST, max: MIN_LIST });
  const drag = useRef<{ x: number; width: number } | null>(null);
  const measure = () => ({ now: list.current?.offsetWidth ?? 0, available: list.current?.parentElement?.clientWidth ?? 0 });

  useEffect(() => {
    const pane = list.current;
    if (!pane) return;
    const watch = new ResizeObserver(() => {
      setSize({ now: pane.offsetWidth, max: clampWidth(Infinity, pane.parentElement?.clientWidth ?? 0) });
    });
    watch.observe(pane);
    if (pane.parentElement) watch.observe(pane.parentElement);
    return () => watch.disconnect();
  }, [list]);

  const resize = (width: number) => {
    const next = clampWidth(width, measure().available);
    showWidth(next);
    return next;
  };
  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { x: event.clientX, width: measure().now };
  };
  const onPointerMove = (event: PointerEvent) => {
    if (drag.current && event.clientX !== drag.current.x) resize(drag.current.width + event.clientX - drag.current.x);
  };
  const stop = (event: PointerEvent) => {
    if (drag.current && event.clientX !== drag.current.x) rememberWidth(measure().now);
    drag.current = null;
  };
  const onKeyDown = (event: KeyboardEvent) => {
    const { now } = measure();
    const target = { ArrowLeft: now - STEP, ArrowRight: now + STEP, Home: 0, End: Infinity }[event.key];
    if (target === undefined) return;
    event.preventDefault();
    rememberWidth(resize(target));
  };
  const reset = () => {
    showWidth(undefined);
    rememberWidth(undefined);
  };

  return (
    <div
      role="separator"
      tabIndex={0}
      aria-orientation="vertical"
      aria-label="Width of the job list"
      aria-valuenow={size.now}
      aria-valuemin={MIN_LIST}
      aria-valuemax={size.max}
      title="Drag to resize. Double-click to reset."
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={stop}
      onPointerCancel={stop}
      onMouseDown={(event) => event.preventDefault()}   // dragging must not select text
      onDoubleClick={reset}
      onKeyDown={onKeyDown}
      className="group absolute inset-y-0 -left-1 z-20 w-3 cursor-col-resize touch-none outline-none select-none max-lg:hidden"
    >
      <span aria-hidden className={cn('absolute inset-y-0 left-0.5 w-0.75 opacity-0 transition-opacity', ACTIVE, 'group-hover:opacity-100')} />
      <span aria-hidden className={cn('absolute top-1/2 left-0 h-10 w-1.5 -translate-y-1/2 rounded-full bg-input', ACTIVE)} />
    </div>
  );
}
