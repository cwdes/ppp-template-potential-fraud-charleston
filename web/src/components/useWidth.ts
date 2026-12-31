import { useLayoutEffect, useRef, useState } from 'react';

/** An element's width in pixels, kept current. Charts draw at real size, so their text never shrinks on a phone. */
export function useWidth<T extends HTMLElement>(before = 552) {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(before);
  useLayoutEffect(() => {
    const element = ref.current;
    if (!element || typeof ResizeObserver === 'undefined') return;
    const measure = () => { if (element.clientWidth) setWidth(element.clientWidth); }; // 0 while its page is hidden
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return [ref, width] as const;
}
