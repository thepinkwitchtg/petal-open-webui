// 🌸 petal · how every petal call is signed in, on 0.14's browser sessions
//
// upstream 0.14 keeps the browser's credential in an http-only cookie and clears the old localStorage token on load,
// so a petal call never reads localStorage: in a browser the token is '' and the cookie speaks for her (a fetch to
// this origin carries it), and only the native bridge hands a bearer. upstream's own calls do the same
// (`...(token && { authorization })`). hush.js (a plain static script) asks through `window.petalSession`.
import { getAccessToken, hasSession, sessionRevision } from '$lib/stores/session';

/** the bearer to send, when there is one ('' in a browser: its cookie speaks) */
export const petalToken = (): string => {
	try {
		return getAccessToken() ?? '';
	} catch {
		return '';
	}
};

/** signed in: a browser session (its cookie) or a native bearer */
export const petalSignedIn = (): boolean => {
	try {
		return hasSession() || !!getAccessToken();
	} catch {
		return false;
	}
};

/** has the app said anything about her session yet (signed in or out)? before that, a petal script may still ask:
 *  her cookie answers for her, and a refusal is only a miss */
export const petalSessionKnown = (): boolean => {
	try {
		return sessionRevision() > 0;
	} catch {
		return false;
	}
};

/** the auth header for a petal call: a bearer only when there is one, never `Bearer ` with nothing after it */
export const petalAuth = (token: string | null | undefined = petalToken()): Record<string, string> =>
	token ? { authorization: `Bearer ${token}` } : {};

// hush.js and any other static petal script read the session here (they can't import the app's modules)
if (typeof window !== 'undefined') {
	(window as unknown as { petalSession?: unknown }).petalSession = {
		signedIn: petalSignedIn,
		known: petalSessionKnown,
		token: petalToken
	};
}
