// 🎀 A-DIARY (dec 31) · her own marks, the ones her diary and her trip markers wear. A-NOEMOJI's sweep took them for strays;
// "they are hers, not strays" (lily, dec 31) · this is their one home: every place that wears one takes it from here, so a
// mark is changed in one line · a trip wears its substance's own emoji, from her table (trip-markers/substances.json)
import { calm } from '$lib/utils/petal-calm';

export const MARKS = {
	climax: '🦋',
	vow: '🔥',
	monsters: '👽',
	owned: '🔮', // a climax's quality: owned · received · hollow
	received: '💗',
	hollow: '🕳️',
	diary: '📔',
	petal: '🌸', // petal may read
	paths: '🌿', // her moved paths, beside the diary
	gathered: '🌷' // a trip gathered in its folder
} as const;

export type PetalMarkName = keyof typeof MARKS;

/** a climax's quality as she reads it ('🔮 owned') · a word nobody here knows stays that word */
export const qualityText = (quality: string | null | undefined): string => {
	if (!quality) return '';
	return quality === 'owned' || quality === 'received' || quality === 'hollow' ? `${MARKS[quality]} ${quality}` : quality;
};

/** a part's name in her eyes: the climax trail and her vow keep the mark their name opens on ('🦋 climax trail'), any
 *  other part shows its words alone, as A-NOEMOJI left it */
export const partName = (source: string | null | undefined): string => {
	const words = calm(source);
	const mark = [MARKS.climax, MARKS.vow].find((m) => (source ?? '').startsWith(`${m} `));
	return mark ? `${mark} ${words}` : words;
};
