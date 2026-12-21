// 🧪 petal-regression · the page's pieces under vitest (node): $lib is this fork's src/lib, the heavy neighbours are
// mocked inside each test · run from the fork's root: npx vitest run --config petal-regression/unit/vitest.config.mjs
import { fileURLToPath } from 'node:url';

const fork = fileURLToPath(new URL('../..', import.meta.url));
const lib = fileURLToPath(new URL('../../src/lib', import.meta.url));

export default {
	root: fork,
	resolve: { alias: [{ find: /^\$lib\//, replacement: lib + '/' }, { find: /^\$lib$/, replacement: lib }] },
	test: {
		environment: 'node',
		include: ['petal-regression/unit/*.test.ts'],
		restoreMocks: false,
		testTimeout: 20000,
		cache: false
	}
};
