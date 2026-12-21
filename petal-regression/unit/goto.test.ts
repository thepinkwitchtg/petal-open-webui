// 🧪 A61 · a goto never moves her selection: on her path it only scrolls; another branch asks first, and her yes
// lands where she last wrote under it (never the newest regen at every turn)
import { describe, expect, it } from 'vitest';

import { latestLeafUnder, onPath } from '$lib/utils/petal-goto';

type M = { parentId: string | null; childrenIds: string[]; timestamp: number };

// her path: u1 → a1 (older, hers) · u2 → a2 · u3 → a3 (older, hers) · u4 → a4 · newest siblings a1b, a3b are leaves
function regens() {
	const messages: Record<string, M> = {};
	const add = (id: string, parentId: string | null, timestamp: number) => {
		messages[id] = { parentId, childrenIds: [], timestamp };
		if (parentId) messages[parentId].childrenIds.push(id);
	};
	add('u1', null, 1);
	add('a1', 'u1', 2);
	add('a1b', 'u1', 3);
	add('u2', 'a1', 4);
	add('a2', 'u2', 5);
	add('u3', 'a2', 6);
	add('a3', 'u3', 7);
	add('a3b', 'u3', 8);
	add('u4', 'a3', 9);
	add('a4', 'u4', 10);
	return { messages, currentId: 'a4' as string | null };
}

describe('A61 · on her path', () => {
	it('knows every message above where she is', () => {
		const h = regens();
		for (const id of ['u1', 'a1', 'u2', 'a2', 'u3', 'a3', 'u4', 'a4']) expect(onPath(h, id)).toBe(true);
	});

	it('the newest regens she left are not on it', () => {
		const h = regens();
		expect(onPath(h, 'a1b')).toBe(false);
		expect(onPath(h, 'a3b')).toBe(false);
		expect(onPath(h, 'nope')).toBe(false);
	});

	it('nothing to walk is never on it, and a cycle never loops', () => {
		expect(onPath(null, 'a')).toBe(false);
		expect(onPath({ messages: {}, currentId: null }, 'a')).toBe(false);
		const loop = {
			messages: {
				x: { parentId: 'y', childrenIds: [], timestamp: 1 },
				y: { parentId: 'x', childrenIds: [], timestamp: 2 }
			},
			currentId: 'x'
		};
		expect(onPath(loop, 'y')).toBe(true);
		expect(onPath(loop, 'z')).toBe(false);
	});

	it('asking never changes anything', () => {
		const h = regens();
		const before = JSON.stringify(h);
		onPath(h, 'a3b');
		latestLeafUnder(h, 'a1b');
		expect(JSON.stringify(h)).toBe(before);
	});
});

describe('A61 · her yes on another branch', () => {
	it('a leaf is its own place', () => {
		expect(latestLeafUnder(regens(), 'a1b')).toBe('a1b');
	});

	it('below a message, the leaf she wrote on last, not the newest sibling at every turn', () => {
		const h = regens();
		// under u3 the newest regen is a3b (8), but she wrote on a3's branch later (a4 at 10)
		expect(latestLeafUnder(h, 'u3')).toBe('a4');
		expect(latestLeafUnder(h, 'u1')).toBe('a4');
	});

	it('a tie keeps the leaf first met, and an unknown id stays itself', () => {
		const h = regens();
		h.messages.a4.timestamp = 8; // a3b and a4 tie: a3b is met first (a shallower leaf)
		expect(latestLeafUnder(h, 'u3')).toBe('a3b');
		expect(latestLeafUnder(h, 'ghost')).toBe('ghost');
	});
});
