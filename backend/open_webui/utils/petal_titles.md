<!-- 📜 the title ask (A53) · what Petal reads when she names a chat. she reads the whole conversation first,
     as its own turns, then these words as the last message.

     your copy wins whole: Petal-App-Data/petal-open-webui/titles.md (Settings → 🌸 Petal → 📜 Titles)
     an emptied ask writes no titles at all · comments like this one never reach her

     facts come by slot. a line whose slot is empty right now stays unsaid; a line with an unknown slot is skipped
       {{user}}           your name today (names.json, else "her")
       {{title}}          the chat's title right now (empty while it is still "New Chat" or the first message)
       {{earlier}}        titles this chat wore before, newest first
       {{turns}}          her replies in the conversation so far
       {{gap}}            how long the chat rested before this return (empty when it isn't a return)
       {{left_out}}       messages from the middle left out to fit her window (empty when none)
       {{max_chars}}      the longest title kept whole
       {{conversation}}   the conversation written out right here (then it isn't replayed as turns) -->

Give this conversation a title for the chat list.
It is called "{{title}}" right now.
Titles it wore before: {{earlier}}
It rested {{gap}} before this return.
({{left_out}} messages from its middle are left out here.)
Answer with the title alone, on one line: at most {{max_chars}} characters, no quotes.
