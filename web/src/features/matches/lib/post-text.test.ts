import { expect, it } from 'vitest';

import { toBlocks } from './post-text';

it('finds headings and lists in a post without formatting', () => {
  const text = 'We build tools for teams.\nWhat you will do\nBuild the web app in React.\nReview code every day.\nTalk to users.\nPay:\n$5,000 a month, paid monthly.';
  expect(toBlocks(text)).toEqual([
    { type: 'paragraph', lines: ['We build tools for teams.'] },
    { type: 'heading', lines: ['What you will do'] },
    { type: 'list', lines: ['Build the web app in React.', 'Review code every day.', 'Talk to users.'] },
    { type: 'heading', lines: ['Pay'] },
    { type: 'paragraph', lines: ['$5,000 a month, paid monthly.'] },
  ]);
});

it('reads typed bullets and copes with empty text', () => {
  expect(toBlocks('- React\n• Node')).toEqual([{ type: 'list', lines: ['React', 'Node'] }]);
  expect(toBlocks('')).toEqual([]);
});
