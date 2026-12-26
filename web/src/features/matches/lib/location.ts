const split = (location: string) => location.replace(/\s+/g, ' ').trim().split(', ').map((place) => place.replace(/\.$/, '')).filter(Boolean);

const UNITED_STATES = /^(?:us|usa|u\.s|united states)$/i;
const EVERYWHERE = /^(?:(?:fully )?remote[\s,:(-]*)?(?:worldwide|global|(?:work )?anywhere(?: in the world)?)\)?$/i;
const NOWHERE_NAMED = /^(?:(?:fully |100% )?remote|удал[её]нно|удал[её]нка)$/i;

const NOT_A_PLACE = /\d|\. |remote|удал[её]н/i;

/**
 * The country of Georgia, by its exact name: "South Georgia" is an island territory, and "Atlanta, Georgia, US" is a state.
 * A list of country codes says GE.
 */
function homeOf(places: string[]) {
  if (places.length <= 3 && places.some((place) => UNITED_STATES.test(place))) return undefined;
  const codes = places.every((place) => /^[A-Z]{2}$/.test(place));
  return places.find((place) => /^(?:georgia|грузия)$/i.test(place) || (codes && place === 'GE'));
}

/** For one line in the list: the home country first, then how many more. */
export function briefLocation(location: string) {
  const places = split(location);
  if (!places.length) return 'Location not stated';
  if (places.length < 3) return places.join(', ');
  const first = homeOf(places) ? 'Georgia' : places[0] ?? '';
  return `${first} + ${places.length - 1} more`;
}

/**
 * Where the post lets you work from, as a sentence. Only clear cases become a sentence:
 * posts also put time zones, contract types or whole paragraphs here, and those are quoted as they are.
 */
export function locationLine(location: string): { text: string; all?: string } {
  const places = split(location);
  const whole = places.join(', ');
  if (!whole || NOWHERE_NAMED.test(whole)) return { text: 'The post doesn’t say which countries' };
  if (EVERYWHERE.test(whole)) return { text: 'Open worldwide' };

  const isList = places.length >= 3 && places.every((place) => place.length <= 45 && !NOT_A_PLACE.test(place));
  const isLong = places.length > 5;
  if (homeOf(places) && (isList || places.length <= 2)) {
    const others = places.filter((place) => place !== homeOf(places));
    if (!others.length) return { text: 'Open to Georgia' };
    return isLong ? { text: `Open to Georgia and ${others.length} other places`, all: whole } : { text: `Open to Georgia, ${others.join(', ')}` };
  }
  const namesTheState = !homeOf(places) && places.some((place) => /^georgia$/i.test(place));
  if (isList && !namesTheState) {
    return isLong ? { text: `Open to ${places.length} places. Georgia isn’t named.`, all: whole } : { text: `Open to ${whole}. Georgia isn’t named.` };
  }
  return whole.length > 120 ? { text: `The post says: “${whole.slice(0, 110).trimEnd()}...”`, all: whole } : { text: `The post says: “${whole}”` };
}
