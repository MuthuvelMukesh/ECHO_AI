"use strict";
const $ = id => document.getElementById(id);
const fields = ["title","content","tone","length","audience","goal","voice","avoid","brief"];
const choices = new Map();
let campaign, dirty = false, timer, saving, busy = false;
const notice = text => $("notice").textContent = text;
const report = error => notice(error.message);

async function api(path, method="GET", body) {
    const response = await fetch(path, {
        method, headers: {"Content-Type":"application/json"}, body: JSON.stringify(body)
    });
    const data = await response.json();
    if (!response.ok) throw Error(data.error || "Request failed");
    return data;
}

function button(parent, text, action) {
    const el = document.createElement("button");
    el.textContent = text;
    el.onclick = () => Promise.resolve().then(action).catch(report);
    parent.append(el);
    return el;
}

async function refresh() {
    const {items} = await api("/campaigns");
    const nav = document.querySelector("nav");
    nav.replaceChildren();
    for (const item of items) {
        const b = button(nav, item.title, () => openCampaign(item.id));
        if (item.id === campaign?.id) b.className = "active";
    }
    return items;
}

function changed() {
    dirty = true;
    $("saved").textContent = "Unsaved";
    clearTimeout(timer);
    timer = setTimeout(() => save().catch(report), 650);
}

async function save() {
    while (saving) await saving;
    if (!dirty) return;
    dirty = false;
    const {id,version,data} = campaign;
    saving = api(id ? "/campaigns/"+id : "/campaigns", id ? "PUT":"POST", {version,data})
        .then(result => {
            Object.assign(campaign,result);
            $("remove").hidden = false;
            if (!dirty) $("saved").textContent = "Saved";
        }).catch(error => {
            dirty = true;
            $("saved").textContent = "Save failed";
            throw error;
        }).finally(() => saving = null);
    await saving;
    if (dirty) return save();
    await refresh();
}

async function openCampaign(id) {
    if (busy) return;
    busy = true;
    $("studio").inert = true;
    try {
        await save();
        campaign = id ? await api("/campaigns/"+id) : {
            data:{assets:{}, platforms:["LinkedIn Main Feed Post"]}
        };
        const d = campaign.data;
        for (const key of fields) {
            const el = $(key);
            el.value = d[key] ?? el.options?.[0].value ?? "";
            d[key] = el.value;
            el.oninput = () => {
                d[key] = el.value;
                if (key === "content") render();
                changed();
            };
        }
        for (const [name,input] of choices) input.checked = d.platforms.includes(name);
        $("saved").textContent = id ? "Saved" : "New";
        $("remove").hidden = !id;
        notice("");
        render();
        await refresh();
    } finally {
        busy = false;
        $("studio").inert = false;
    }
}

function check(text) {
    const unsupported = text.match(/“[^”]+”|"[^"]+"|\b\d+(?:[.,]\d+)*%?/g) || [];
    const missing = unsupported.filter(s => !campaign.data.content.includes(s.replace(/^["“]|["”]$/g,"")));
    return missing.length ? "Check against source: "+[...new Set(missing)].join(", ") : "";
}

function render() {
    const container = $("assets");
    const assets = campaign.data.assets;
    container.replaceChildren();
    $("export").disabled = !Object.values(assets).some(a => a.approved);
    if (!Object.keys(assets).length) {
        const p = document.createElement("p");
        p.textContent = "Choose formats and generate drafts. Edit here, then approve the pieces you want to export.";
        container.append(p);
    }
    for (const [name,a] of Object.entries(assets)) {
        const card = document.createElement("article");
        const title = document.createElement("h3");
        title.textContent = name;
        card.append(title);
        container.append(card);
        const warning = document.createElement("output");
        warning.textContent = a.error || "";
        card.append(warning);
        if (!a.text && a.error) {
            button(card,"Retry",()=>run([name]));
            continue;
        }
        const input = document.createElement("textarea");
        input.setAttribute("aria-label", name);
        input.rows = 9;
        input.maxLength = 30000;
        input.value = a.text;
        input.readOnly = !!a.approved;
        const notes = document.createElement("output");
        notes.textContent = check(a.text);
        const label = document.createElement("label");
        const approved = document.createElement("input");
        approved.type = "checkbox";
        approved.checked = !!a.approved;
        approved.disabled = !a.text.trim();
        approved.onchange = () => { a.approved = approved.checked; changed(); render(); };
        label.append(approved,"Approved · lock draft");
        card.append(input,notes,label);
        let before;
        input.onfocus = () => before = a.text;
        input.oninput = () => {
            if (before !== undefined) {
                remember(a,before);
                before = undefined;
                undo.hidden = false;
            }
            a.text = input.value;
            approved.disabled = !a.text.trim();
            notes.textContent = check(a.text);
            changed();
        };
        button(card,"Copy",async () => { await navigator.clipboard.writeText(a.text); notice("Copied."); });
        if (a.approved) continue;
        const undo = button(card,"Restore previous",()=>{
            a.text = a.history.pop();
            a.error = "";
            changed();
            render();
        });
        undo.hidden = !a.history.length;
        button(card,"Regenerate",()=>run([name]));
        button(card,"Rewrite selection",()=>{
            const start = input.selectionStart, end = input.selectionEnd;
            if (end === start) return notice("Highlight text in the draft first.");
            return run([name],{start,end});
        });
    }
}

function remember(asset,text) {
    asset.history = [...asset.history.slice(-4), text];
}

async function run(names,range) {
    if (busy) return;
    const d = campaign.data;
    if (!d.content.trim()) return notice("Add source content first.");
    if (!names.length) return notice("Select another format or regenerate an unlocked draft.");
    busy = true;
    $("studio").inert = true;
    try {
        changed();
        await save();
        const {assets, ...brief} = d;
        for (const [i,name] of names.entries()) {
            const a = assets[name] ||= {text:"",history:[]};
            if (a.approved) continue;
            notice("Generating "+(i+1)+" of "+names.length+" · "+name);
            const selection = range ? a.text.slice(range.start,range.end) : "";
            try {
                const {results:[r]} = await api("/repurpose","POST",{...brief,platforms:[name],selection});
                if (r.error) throw Error(r.error);
                const next = range ? a.text.slice(0,range.start)+r.content+a.text.slice(range.end) : r.content;
                if (next.length > 30000) throw Error("Replacement too long. Try a shorter selection.");
                if (a.text) remember(a,a.text);
                Object.assign(a,{text:next,error:"",model:r.model,promptVersion:r.promptVersion});
            } catch (error) {
                a.error = error.message;
            }
            render();
            changed();
            await save();
        }
        notice(names.some(n=>assets[n].error) ? "Some drafts need attention. Your work is saved." : "Drafts saved. Verify facts before approving.");
        updateUsage(await api("/api-status"));
    } finally {
        busy = false;
        $("studio").inert = false;
    }
}

function updateUsage(s) {
    $("usage").textContent = s.username+"  ·  "+s.daily_usage+"/"+s.daily_limit+" calls today  ·  "+s.shared_remaining+" shared left";
}

$("generate").onclick = () => run(campaign.data.platforms.filter(n=>!campaign.data.assets[n]?.text)).catch(report);
$("create").onclick = () => openCampaign().catch(report);
$("extract").onclick = () => {
    $("brief").value = (campaign.data.content.match(/[^.!?\n]+[.!?]?/g)||[]).slice(0,3).join("\n").slice(0,1500);
    $("brief").oninput();
};
$("remove").onclick = async () => {
    if (busy || !confirm("Delete this campaign and its drafts permanently?")) return;
    try {
        await save();
        $("studio").inert = true;
        await api("/campaigns/"+campaign.id,"DELETE",{version:campaign.version});
        await openCampaign();
    } catch(e) {report(e);}
    finally { $("studio").inert = false; }
};
$("export").onclick = () => {
    const d = campaign.data;
    const parts = Object.entries(d.assets).filter(([,a])=>a.approved).map(([n,a])=>"## "+n+"\n\n"+a.text);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob(["# "+(d.title||"Campaign")+"\n\n"+parts.join("\n\n")],{type:"text/markdown"}));
    link.download = "echo-campaign.md";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
$("logout").onclick = async () => {
    try { await save(); await api("/logout","POST",{}); location.reload(); }
    catch(e) { report(e); }
};
window.onbeforeunload = e => { if (dirty || saving || busy) { e.preventDefault(); e.returnValue = ""; } };
$("auth").onsubmit = async e => {
    e.preventDefault();
    const credentials = {username:$("username").value,password:$("password").value};
    try {
        if (e.submitter?.value === "register") await api("/register","POST",credentials);
        await api("/login","POST",credentials);
        location.reload();
    } catch(error) { $("authError").textContent = error.message; }
};

async function start() {
    let status;
    try { status = await api("/verify"); }
    catch { $("auth").hidden = false; return; }
    $("studio").hidden = $("logout").hidden = false;
    updateUsage(status);
    for (const key of fields) if ($(key).tagName !== "SELECT" && $(key).maxLength < 0) $(key).maxLength = 1500;
    for (const name of status.formats) {
        const input = document.createElement("input");
        input.type = "checkbox";
        choices.set(name,input);
        input.onchange = () => {
            campaign.data.platforms = [...choices].filter(([,el])=>el.checked).map(([n])=>n);
            changed();
        };
        const label = document.createElement("label");
        label.append(input,name);
        const favorite = ["LinkedIn Main Feed Post","Instagram Feed Caption","YouTube Script Outline"].includes(name);
        $(favorite?"favorites":"formats").append(label);
    }
    const items = await refresh();
    await openCampaign(items[0]?.id);
    if (localStorage.getItem("echo-ai-draft")) {
        const recover = button(document.querySelector("aside"),"Import old draft",async ()=>{
            if (busy || !confirm("Save the previous browser draft to this account?")) return;
            const old = JSON.parse(localStorage.getItem("echo-ai-draft"));
            await openCampaign();
            for (const key of ["content","tone","length"]) {
                if (typeof old[key] === "string") {
                    $(key).value = old[key];
                    $(key).oninput();
                }
            }
            for (const [name,input] of choices) input.checked = !!old.platforms?.includes(name);
            choices.values().next().value.onchange();
            await save();
            localStorage.removeItem("echo-ai-draft");
            recover.remove();
        });
    }
    if (!status.configured) notice("Editing is available. Set GEMINI_API_KEY and GEMINI_MODEL in backend/.env to generate.");
}
start().catch(report);
