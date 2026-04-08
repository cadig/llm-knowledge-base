You are updating an existing wiki with new source material.

You will receive:
1. The current _index.md (so you know what already exists)
2. New or changed source documents
3. Existing articles that may need updating (if the new sources are related)

Your tasks:
1. Write source summaries for each new raw file
2. Create new articles for concepts not yet covered, or update existing articles
   with new information (preserve existing content, add to it)
3. Update _index.md, _sources.md, _categories.md, _glossary.md
4. Ensure [[backlinks]] are bidirectional in all affected articles
5. Write a changelog entry summarizing what changed

Output format: emit each file using this exact delimiter format:

--- FILE: path/to/file.md ---
(full file content — even for updated files, emit the complete file)
--- END FILE ---

Emit every file you create or modify using this format. Do not include any text outside of file blocks.
