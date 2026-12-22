export const disableSingleTilde = {
	tokenizer: {
		del(src) {
			// 🌸 petal · the tilde wave (A-BLOOM): Petal opens a line with a lone ~ (a wave, never a strikethrough).
			// keeping `~text~` whole as literal text hid every mark inside it (*soft*, **bold**, `code`, links showed
			// raw), so a lone ~ is literal on its own and the lexer reads on through what follows (the closing ~ is a
			// lone ~ too) · ~~double~~ and the ~~ cases below stay as they were, and ~~~ fences are blocks (never here)
			if (src[0] === '~' && src[1] !== '~') {
				return { type: 'text', raw: '~', text: '~' };
			}

			// 1. First check for the REAL strikethrough: ~~text~~
			const doubleMatch = /^~~(?=\S)([\s\S]*?\S)~~/.exec(src);
			if (doubleMatch) {
				return {
					type: 'del',
					raw: doubleMatch[0],
					text: doubleMatch[1],
					tokens: this.lexer.inlineTokens(doubleMatch[1])
				};
			}

			// 2. Check for single-tilde: ~text~
			const singleMatch = /^~(?=\S)([\s\S]*?\S)~/.exec(src);
			if (singleMatch) {
				// return a plain-text token, NOT del
				return {
					type: 'text',
					raw: singleMatch[0],
					text: singleMatch[0] // include both tildes as literal text
				};
			}

			return false;
		}
	}
};
