ObjC.import('Foundation');

function run() {
    const bytes = $.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile;
    const input = ObjC.unwrap($.NSString.alloc.initWithDataEncoding(bytes, $.NSUTF8StringEncoding));
    const p = JSON.parse(input);
    const app = Application('Notes');
    function fail(message) { throw new Error(message); }
    function note(id) {
        const n = app.notes.byId(id);
        if (!n.exists()) fail('NOT_FOUND: Note does not exist. Search again.');
        return n;
    }
    function allFolders() {
        const result = [];
        function walk(parent, depth) {
            if (depth > 100) fail('UNSUPPORTED: Folder hierarchy too deep.');
            for (let i = 0; i < parent.folders.length; i++) {
                const f = parent.folders[i]; result.push(f); walk(f, depth + 1);
            }
        }
        app.accounts().forEach(a => walk(a, 0));
        return result;
    }
    function folder(id) {
        const direct = app.folders.byId(id);
        if (direct.exists()) return direct;
        const f = allFolders().find(f => f.id() === id);
        if (!f) fail('NOT_FOUND: Folder does not exist. List locations again.');
        return f;
    }
    function summary(n) {
        return {id: n.id(), title: n.name(), modified: n.modificationDate().toISOString(),
            folder_id: n.container().id(), protected: n.passwordProtected(), shared: n.shared()};
    }
    function unlocked(n) {
        if (n.passwordProtected()) fail('LOCKED: Password-protected notes are not supported.');
    }
    function revision(n) {
        if (n.modificationDate().toISOString() !== p.expected_modified) {
            fail('CONFLICT: Note changed. Read it again before retrying.');
        }
    }
    function html(text) {
        return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .split(/\r?\n/).map(line => '<div>' + (line || '<br>') + '</div>').join('');
    }
    function hasRichText(n) {
        // Only plain div/br bodies are safe to reimport without losing native styles.
        return /<[^>]+>/.test(n.body().replace(/<\/?div>|<br\s*\/?>/gi, ''));
    }
    let result;
    if (p.action === 'locations') {
        result = {accounts: app.accounts().map(a => ({id: a.id(), name: a.name()})),
            folders: allFolders().map(f => ({id: f.id(), name: f.name(),
                parent_id: f.container().id(), shared: f.shared()}))};
    } else if (p.action === 'search') {
        const collection = p.folder_id ? folder(p.folder_id).notes : app.notes;
        const ids = collection.id();
        const titles = collection.name();
        const matches = ids.map((id, i) => ({id: id, title: titles[i]}))
            .filter(n => n.title.toLowerCase().includes(p.query.toLowerCase()));
        result = {notes: matches.slice(p.offset, p.offset + p.limit), total: matches.length,
            next_offset: p.offset + p.limit < matches.length ? p.offset + p.limit : null};
    } else if (p.action === 'read') {
        const n = note(p.note_id);
        unlocked(n);
        const text = n.plaintext();
        const body = n.body();
        result = Object.assign(summary(n), {text: text.slice(0, p.max_chars),
            html: body.slice(0, p.max_chars), truncated: text.length > p.max_chars || body.length > p.max_chars,
            attachment_count: n.attachments.length});
    } else if (p.action === 'snapshot' || p.action === 'prepare_append') {
        const n = note(p.note_id);
        unlocked(n);
        if (p.action === 'prepare_append') revision(n);
        result = Object.assign(summary(n), {text: n.plaintext(),
            has_rich_text: hasRichText(n), attachment_ids: Array.from(new Set(n.attachments.id()))});
        if (p.action === 'prepare_append') app.show(n);
    } else if (p.action === 'create') {
        const target = p.folder_id ? folder(p.folder_id) : app.defaultAccount.defaultFolder;
        const n = app.Note({body: html(p.title + '\n' + p.text)});
        target.notes.push(n);
        result = summary(n);
    } else if (p.action === 'update') {
        const n = note(p.note_id);
        unlocked(n);
        revision(n);
        if (n.attachments.length > 0) fail('UNSUPPORTED: Whole-body replacement can delete attachments. Use append for native in-place insertion.');
        if (p.mode === 'append' && hasRichText(n)) fail('UNSUPPORTED: Appending to formatted notes requires the native editor to preserve styles.');
        n.body = p.mode === 'append' ? n.body() + html(p.text) : html(p.text);
        result = summary(n);
    } else if (p.action === 'move') {
        const n = note(p.note_id);
        revision(n);
        const target = folder(p.folder_id);
        if (n.container().container().id() !== target.container().id()) {
            // Resolve account ownership by walking folder containers for nested folders.
            function accountId(item) {
                let c = item;
                const accountIds = app.accounts.id();
                for (let i = 0; i < 100; i++) {
                    const id = c.id();
                    if (accountIds.indexOf(id) >= 0) return id;
                    c = c.container();
                }
                fail('UNSUPPORTED: Cannot resolve account.');
            }
            if (accountId(n.container()) !== accountId(target)) fail('UNSUPPORTED: Cross-account moves are disabled.');
        }
        app.move(n, {to: target});
        result = summary(note(p.note_id));
    } else if (p.action === 'delete') {
        const n = note(p.note_id);
        revision(n);
        app.delete(n);
        result = {deleted: true, note_id: p.note_id};
    } else if (p.action === 'create_folder') {
        const parent = p.parent_folder_id ? folder(p.parent_folder_id)
            : p.account_id ? app.accounts.byId(p.account_id) : app.defaultAccount;
        if (!parent.exists()) fail('NOT_FOUND: Parent account or folder does not exist.');
        const duplicate = parent.folders.whose({name: p.name})();
        if (duplicate.length) fail('CONFLICT: A folder with this name already exists in the parent.');
        const f = app.Folder({name: p.name});
        parent.folders.push(f);
        result = {id: f.id(), name: f.name(), parent_id: f.container().id()};
    } else if (p.action === 'show') {
        const n = note(p.note_id);
        app.show(n);
        app.activate();
        result = {shown: true, note_id: p.note_id};
    } else {
        fail('INVALID: Unknown action.');
    }
    return JSON.stringify(result);
}
