// 🧪 A-DIARY · a strain kept in her table, the page's side: pickable at once (a read of her table that left before the write
// is followed by another), what the rig says when her file moved comes whole (its code, the strain that stands there), a
// strain's numbers in few words · the rig's side: py/units_strains.py, api/strains.py · as she taps it: page/strains.py
import { get } from 'svelte/store';
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('$lib/constants', () => ({ WEBUI_API_BASE_URL: '/api/v1' }));
vi.mock('$lib/utils/petal-auth', () => ({ petalToken: () => 'stand-in', petalSignedIn: () => true, petalAuth: () => ({ Authorization: 'Bearer stand-in' }) }));
vi.mock('$lib/apis/chats', () => ({ getChatById: vi.fn(), getChatPinnedStatusById: vi.fn(), toggleChatPinnedStatusById: vi.fn(), updateChatFolderIdById: vi.fn() }));
vi.mock('$lib/stores/chatList', () => ({ refreshSidebar: vi.fn() }));
vi.mock('svelte-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), message: vi.fn() } }));

import { isStrainMoved, lookStrain } from '$lib/apis/petal-markers';
import { keepStrain, markersNow, refreshMarkers, strainText, takeBackStrain, writeMarker } from '$lib/utils/petal-markers';

/** her table on a stand-in rig: `/now` answers what the table held when the read left, `delay` ms later */
const rig = { strains: ['b+'], delay: 0, asked: [] as string[], refuse: null as { status: number; detail: unknown } | null };
const answer = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body });

beforeEach(() => {
	Object.assign(rig, { strains: ['b+'], delay: 0, asked: [], refuse: null });
	markersNow.set(null);
	vi.stubGlobal('fetch', async (url: string, init: { method?: string; body?: string } = {}) => {
		rig.asked.push(`${init.method ?? 'GET'} ${url.replace('/api/v1/petal/markers', '')}`);
		if (url.endsWith('/now')) {
			const held = [...rig.strains];
			await new Promise((r) => setTimeout(r, rig.delay));
			return answer(200, { now: 1, table: [{ key: 'mushrooms', strains: held.map((key) => ({ key })) }] });
		}
		if (rig.refuse) return answer(rig.refuse.status, { detail: rig.refuse.detail });
		const body = JSON.parse(init.body ?? '{}');
		if (url.endsWith('/strain/undo')) {
			rig.strains = rig.strains.filter((s) => s !== 'moonpetal');
			return answer(200, { backup: 'b2' });
		}
		if (url.endsWith('/strain') && !body.dry_run) rig.strains.push('moonpetal');
		return answer(200, { key: 'moonpetal', added: true, written: true, backup: 'b1', sha: 's', id: 'x' });
	});
});

const table = () => get(markersNow)?.table?.[0]?.strains.map((s) => s.key);
const NEW = { substance: 'mushrooms', label: 'Moonpetal', potency: 1.4, duration_x: null, note: null };

describe('a strain she keeps', () => {
	it('is in her table before the answer comes back, even when a read had left before the write', async () => {
		rig.delay = 30;
		const early = refreshMarkers(); // the panel just opened: this read leaves with the old table
		const r = await keepStrain(NEW);
		expect(r.key).toBe('moonpetal');
		expect(table()).toEqual(['b+', 'moonpetal']);
		await early;
		expect(rig.asked).toEqual(['GET /now', 'POST /strain', 'GET /now']);
	});

	it('taken back: her table read again after it as well', async () => {
		await keepStrain(NEW);
		await takeBackStrain('b1', 's');
		expect(table()).toEqual(['b+']);
		expect(rig.asked.slice(-2)).toEqual(['POST /strain/undo', 'GET /now']);
	});

	it('a status set, the same: never the picture from before it', async () => {
		rig.delay = 20;
		const early = refreshMarkers();
		rig.strains.push('seen'); // (stands for the line the write adds)
		await writeMarker({ kind: 'status.end', ref: 'x' });
		expect(table()).toEqual(['b+', 'seen']);
		await early;
	});

	it('two looks at once still share one read', async () => {
		rig.delay = 10;
		await Promise.all([refreshMarkers(), refreshMarkers(), refreshMarkers()]);
		expect(rig.asked).toEqual(['GET /now']);
	});
});

describe('what the rig says', () => {
	it('her file moved: the code, the words, and the strain that stands there, whole · nothing read again', async () => {
		const detail = { code: 'changed', message: 'it changed in your file since you opened it', key: 'pe', strain: { label: 'penis envy', potency: 1.2, duration_x: null, note: null } };
		rig.refuse = { status: 409, detail };
		const e = await keepStrain(NEW).catch((x) => x);
		expect(e).toEqual(detail);
		expect(isStrainMoved(e)).toBe(true);
		expect(rig.asked).toEqual(['POST /strain']);
	});

	it('a number that can’t be one: its words', async () => {
		rig.refuse = { status: 400, detail: 'potency should be above 0' };
		const e = await lookStrain('t', { ...NEW, potency: 0, dose: '3.5' }).catch((x) => x);
		expect(e).toBe('potency should be above 0');
		expect([isStrainMoved(e), isStrainMoved(null), isStrainMoved(new Error('x'))]).toEqual([false, false, false]);
	});
});

describe('its numbers, said short', () => {
	it('potency · lasts · only the one that is tuned · none yet', () => {
		expect([
			[1.4, 1.2],
			[1, null],
			[null, 0.9],
			[null, null]
		].map(([potency, duration_x]) => strainText({ potency, duration_x }))).toEqual(['potency × 1.4 · lasts × 1.2', 'potency × 1', 'lasts × 0.9', 'not tuned yet']);
	});
});
