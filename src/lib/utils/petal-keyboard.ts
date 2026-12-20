/* 📱 A-SMALL · her phone's keyboard folds away when she sends (lily, dec 19)
   a device whose keyboard lives on the screen (a coarse pointer: her phone, a tablet) lets the chat field go the
   moment she sends, so the keyboard folds and the reply has the screen; nothing pulls the field back afterwards.
   a desktop keeps the field focused as before. the field only loses focus: its words, hush's whisper drawn in it and
   the whisper she answered (the pin, carried by her send) are untouched */

type Field = { contains?: (n: unknown) => boolean } | null | undefined;
type Focusable = { blur?: () => void } | null | undefined;

/** her keyboard lives on the screen: a coarse pointer, the way hush reads her phone */
export const keyboardOnScreen = (): boolean => {
	try {
		const w = globalThis as unknown as { matchMedia?: (q: string) => { matches: boolean } };
		return typeof w.matchMedia === 'function' && w.matchMedia('(pointer: coarse)').matches === true;
	} catch {
		return false;
	}
};

/** she sent from the field: on a device with a keyboard on the screen the field lets go of focus, so the keyboard
 *  folds (true); a desktop keeps it (false). only the field (or something inside it) is let go, never another
 *  element she's in */
export const foldAfterSend = (fieldId = 'chat-input'): boolean => {
	if (!keyboardOnScreen()) return false;
	try {
		const doc = (globalThis as unknown as { document?: Document }).document;
		const field = doc?.getElementById(fieldId) as Field;
		const active = doc?.activeElement as unknown as Focusable;
		if (field && active && (active === field || field.contains?.(active)) && typeof active.blur === 'function') active.blur();
	} catch {
		/* a page without its field: nothing to let go */
	}
	return true;
};
