// 🧪 unit · A-SMALL · her phone's keyboard folds when she sends: a coarse pointer (her phone, a tablet) is a keyboard
// on the screen, and a send lets the chat field go so it folds; a desktop keeps the field · only the field (or the
// paragraph inside it) is ever let go, never another place she's in
import { afterEach, describe, expect, it } from 'vitest';
import { foldAfterSend, keyboardOnScreen } from '$lib/utils/petal-keyboard';

const g = globalThis as any;

const pointer = (kind: 'coarse' | 'fine' | null) => {
	if (kind === null) delete g.matchMedia;
	else g.matchMedia = (q: string) => ({ matches: q === `(pointer: ${kind})` });
};

/** a page with her chat field (and its paragraph), a tab's field and a note box; `active` is where focus is */
const page = (active: 'field' | 'paragraph' | 'tab' | 'note' | null) => {
	const blurred: string[] = [];
	const doc: any = { body: { id: 'body' } };
	const el = (id: string, parent?: any) => ({
		id,
		parent,
		blur: () => {
			blurred.push(id);
			doc.activeElement = doc.body;
		}
	});
	const field: any = el('chat-input');
	const paragraph: any = el('paragraph', field);
	const tab: any = el('chat-tab-input-1');
	const note: any = el('note-box');
	for (const f of [field, tab]) f.contains = (n: any) => n === f || n?.parent === f;
	const byId: Record<string, any> = { 'chat-input': field, 'chat-tab-input-1': tab, 'note-box': note };
	doc.getElementById = (id: string) => byId[id] ?? null;
	doc.activeElement = { field, paragraph, tab, note }[active as string] ?? doc.body;
	g.document = doc;
	return { blurred, doc };
};

afterEach(() => {
	delete g.matchMedia;
	delete g.document;
});

describe('📱 A-SMALL · her phone’s keyboard folds when she sends', () => {
	it('a coarse pointer is a keyboard on the screen; a fine one is a desktop; no window, no keyboard', () => {
		pointer('coarse');
		expect(keyboardOnScreen()).toBe(true);
		pointer('fine');
		expect(keyboardOnScreen()).toBe(false);
		pointer(null);
		expect(keyboardOnScreen()).toBe(false);
		g.matchMedia = () => {
			throw new Error('no media here');
		};
		expect(keyboardOnScreen()).toBe(false);
	});

	it('her phone: the field she sent from lets go (the keyboard folds)', () => {
		pointer('coarse');
		const { blurred, doc } = page('field');
		expect(foldAfterSend()).toBe(true);
		expect(blurred).toEqual(['chat-input']);
		expect(doc.activeElement.id).toBe('body');
	});

	it('the paragraph inside the field lets go too', () => {
		pointer('coarse');
		const { blurred } = page('paragraph');
		expect(foldAfterSend('chat-input')).toBe(true);
		expect(blurred).toEqual(['paragraph']);
	});

	it('a tab’s own field folds by its own id', () => {
		pointer('coarse');
		const { blurred } = page('tab');
		expect(foldAfterSend('chat-tab-input-1')).toBe(true);
		expect(blurred).toEqual(['chat-tab-input-1']);
	});

	it('another place she is in (a note box) is never let go', () => {
		pointer('coarse');
		const { blurred } = page('note');
		expect(foldAfterSend()).toBe(true); // her phone still says it folds: nothing pulls the field back after
		expect(blurred).toEqual([]);
	});

	it('her phone with focus already gone (her thumb on the arrow took it): nothing to blur, still no refocus', () => {
		pointer('coarse');
		const { blurred } = page(null);
		expect(foldAfterSend()).toBe(true);
		expect(blurred).toEqual([]);
	});

	it('a desktop keeps the field focused, as before', () => {
		pointer('fine');
		const { blurred, doc } = page('field');
		expect(foldAfterSend()).toBe(false);
		expect(blurred).toEqual([]);
		expect(doc.activeElement.id).toBe('chat-input');
	});

	it('a page without its field: folds nothing, never throws', () => {
		pointer('coarse');
		page('field');
		expect(foldAfterSend('a-field-that-is-not-here')).toBe(true);
		delete g.document;
		expect(foldAfterSend()).toBe(true);
	});
});
