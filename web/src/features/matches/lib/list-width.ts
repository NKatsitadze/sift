/** The width of the job list on wide screens, chosen by dragging its edge. Kept in a cookie so the server already draws the page at that width. */
export const WIDTH_COOKIE = 'sift-list-width';
export const MIN_LIST = 288;   // 18rem
export const MIN_DETAIL = 448;   // 28rem, so the open job stays readable

/** The same limits as below, for a window that has become smaller since. */
export const PANES = 'lg:grid-cols-[clamp(18rem,var(--list-width,24rem),calc(100%-28rem))_minmax(0,1fr)] '
  + 'xl:grid-cols-[clamp(18rem,var(--list-width,27rem),calc(100%-28rem))_minmax(0,1fr)]';

export const clampWidth = (width: number, available: number) => Math.round(Math.max(MIN_LIST, Math.min(width, available - MIN_DETAIL)));

/** Cookies can hold anything, so only a sensible whole number counts. */
export function parseWidth(value: string | undefined) {
  if (!value || !/^\d{3,4}$/.test(value)) return undefined;
  const width = Number(value);
  return width >= MIN_LIST ? width : undefined;
}

export function showWidth(width: number | undefined) {
  const style = document.getElementById('content')?.style;
  if (width === undefined) style?.removeProperty('--list-width');
  else style?.setProperty('--list-width', `${width}px`);
}

export function rememberWidth(width: number | undefined) {
  document.cookie = `${WIDTH_COOKIE}=${width ?? ''}; path=/; max-age=${width === undefined ? 0 : 31_536_000}; samesite=lax`;
}
