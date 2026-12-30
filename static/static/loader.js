// 🌸 petal — theme registrar v0.3
// lives in an upstream-empty file. touches no components. rebase-proof.
(() => {
	if (window.__petalTheme) return;
	window.__petalTheme = true;

	const NAME = 'petal';
	const LABEL = 'Petal'; // 🧹 A-NOEMOJI · the theme's name in words
	const META = '#09070f'; // = --petal-seam (tokens.css): a phone's own bar, an installed window's frame, end where the page begins

	const root = document.documentElement;
	const isPetal = () => localStorage.getItem('theme') === NAME;

	// her tab (A-SKIN) · her own picture in a ring of the pink to iris her claude.ai tab wears, so her tabs read as one
	// family (at 16 px the picture alone was a dark smudge). the tab's icon only, and only under her skin: favicon.png,
	// the sidebar's mark and the app icons are never touched · Open WebUI's licence lets a house of 50 people or fewer
	// dress its own icon: a bigger one should take this line out
	const TAB = '/static/petal/tab.png';
	const KEEP = ['href', 'type', 'sizes'];
	const tab = (link) => {
		if (!link.relList || !link.relList.contains('icon')) return;
		if (isPetal()) {
			if ((link.getAttribute('href') || '').endsWith(TAB)) return; // hers already (sveltekit writes every icon's address out in full)
			link.petalWas = KEEP.map((k) => [k, link.getAttribute(k)]);
			link.removeAttribute('sizes');
			link.setAttribute('type', 'image/png');
			link.setAttribute('href', TAB);
		} else if (link.petalWas) {
			for (const [k, v] of link.petalWas) v === null ? link.removeAttribute(k) : link.setAttribute(k, v);
			delete link.petalWas;
		}
	};

	const paint = () => {
		if (isPetal()) {
			// owui strips 'dark' when switching to an unknown theme value —
			// we put it back, because every dark: utility needs it.
			root.classList.add('dark', NAME);
			// their applyTheme writes these four inline; inline beats our
			// stylesheet, so clear them and let the token layer speak.
			['800', '850', '900', '950'].forEach((k) => root.style.removeProperty('--color-gray-' + k));
			const m = document.querySelector('meta[name="theme-color"]');
			if (m) m.setAttribute('content', META);
		} else {
			root.classList.remove(NAME); // owui won't clean up after us
		}
		document.querySelectorAll('link[rel~="icon"]').forEach(tab);
	};

	window.applyTheme = paint; // their hook, our hands

	const graft = (sel) => {
		// identified by its options, not its label — survives i18n and renames.
		// 0.13.5 folded OLED Dark into Dark, so the theme select is the one holding system · dark · light
		const has = (v) => !!sel.querySelector('option[value="' + v + '"]');
		if (!(has('system') && has('dark') && has('light'))) return;
		if (sel.querySelector('option[value="' + NAME + '"]')) return;
		const opt = document.createElement('option');
		opt.value = NAME;
		opt.textContent = LABEL;
		sel.appendChild(opt);
		if (isPetal()) sel.value = NAME;
		console.log('🌸 petal: grafted into theme select');
	};

	const sweep = () => document.querySelectorAll('select').forEach(graft);

	// three nets, because one silent failure is enough
	new MutationObserver((muts) => {
		for (const m of muts)
			for (const n of m.addedNodes) {
				if (n.nodeType !== 1) continue; // skip streaming text nodes
				if (n.tagName === 'SELECT') graft(n);
				else if (n.tagName === 'LINK') tab(n); // the app writes one of its own as it starts
				else if (n.querySelectorAll) n.querySelectorAll('select').forEach(graft);
			}
	}).observe(root, { childList: true, subtree: true });

	document.addEventListener('click', () => setTimeout(sweep, 120), true);
	document.addEventListener('DOMContentLoaded', () => {
		paint();
		sweep();
	});

	paint();
	console.log('🌸 petal registrar alive — theme is', localStorage.getItem('theme'));
})();

// 🌸 petal — rest v0.1 (A32) · a hidden page animates nothing.
// <html data-petal-hidden> while the tab is hidden (the A29 glow keys on it too); every css
// animation, theirs and ours, holds its frame until she's back, then carries on from there.
(() => {
	if (window.__petalRest) return;
	window.__petalRest = true;

	const root = document.documentElement;
	const rest = document.createElement('style');
	rest.id = 'petal-rest';
	rest.textContent =
		'html[data-petal-hidden],html[data-petal-hidden] *,html[data-petal-hidden] *::before,' +
		'html[data-petal-hidden] *::after{animation-play-state:paused!important}';
	document.head.appendChild(rest);

	const mark = () => root.toggleAttribute('data-petal-hidden', document.visibilityState === 'hidden');
	document.addEventListener('visibilitychange', mark);
	mark();
})();

// 🌸 petal — script garden v0.1 · layered under the registrar, never over it.
// each entry wakes one petal script; they load after the registrar, in order.
(() => {
	if (window.__petalGarden) return;
	window.__petalGarden = true;

	// type first (A33): hush and the page type her words through it
	for (const src of ['/static/petal/type.js', '/static/petal/hush.js', '/static/petal/probe.js']) {
		const s = document.createElement('script');
		s.src = src;
		s.async = false; // keep garden order
		s.onerror = () => console.warn('🌸 petal garden: could not load', src);
		document.head.appendChild(s);
	}
})();
