export interface Block { type: 'heading' | 'paragraph' | 'list'; lines: string[] }

const BULLET = /^\s*(?:[•●▪◦‣·–—*-]|\d{1,2}[.)])\s+/;
const isHeading = (line: string, next: string | undefined) =>
  next !== undefined && line.length <= 70 && !BULLET.test(line)
  && /^[^\p{Ll}\d]/u.test(line) && !/[.!?,;]$/.test(line) && (line.endsWith(':') || next.length > line.length);

/**
 * Posts arrive as plain lines, without their original formatting. This guesses headings and lists, so a long post can be skimmed.
 * It only groups lines: no words are changed or dropped, and the result is shown as text, never as HTML.
 */
export function toBlocks(text: string): Block[] {
  const lines = text.split('\n').map((line) => line.trim()).filter(Boolean);
  const blocks: Block[] = [];
  let group: string[] = [];
  const flush = () => {
    const isList = group.length >= 3 && group.every((line) => line.length <= 260);
    if (isList) blocks.push({ type: 'list', lines: group });
    else blocks.push(...group.map((line): Block => ({ type: 'paragraph', lines: [line] })));
    group = [];
  };
  let bullets: string[] = [];
  const flushBullets = () => {
    if (bullets.length) blocks.push({ type: 'list', lines: bullets });
    bullets = [];
  };
  lines.forEach((line, index) => {
    if (BULLET.test(line)) {
      flush();
      bullets.push(line.replace(BULLET, ''));
      return;
    }
    flushBullets();
    if (isHeading(line, lines[index + 1])) {
      flush();
      blocks.push({ type: 'heading', lines: [line.replace(/:$/, '')] });
    } else group.push(line);
  });
  flushBullets();
  flush();
  return blocks;
}
