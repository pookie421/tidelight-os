"use strict";
const $ = selector => document.querySelector(selector);
const all = selector => [...document.querySelectorAll(selector)];
const root = document.documentElement;
const share = "../../overlay/usr/share/";
const icon = name => share + "icons/hicolor/scalable/apps/tidelight-" + name + ".svg";
const symbol = name => share + "tidelight/symbols/" + name + ".svg";
const statusIcon = name => share + "icons/hicolor/scalable/status/tidelight-" + name + "-symbolic.svg";
const token = name => getComputedStyle(root).getPropertyValue("--" + name).trim();
let messageTimer;
function message(text) {
  clearTimeout(messageTimer);
  $("#message").textContent = text;
  messageTimer = setTimeout(() => $("#message").textContent = "", 3200);
}

function route() {
  $("#message").textContent = "";
  const current = all("main section").find(s => "#" + s.id === location.hash) || $("#overview");
  for (const section of all("main section")) section.hidden = section !== current;
  for (const a of all("nav a")) {
    if (a.hash === "#" + current.id) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  window.scrollTo(0, 0);
}
window.addEventListener("hashchange", route);
route();
all("[data-app]").forEach(img => img.src = icon(img.dataset.app));
all("[data-symbol]").forEach(img => img.src = symbol(img.dataset.symbol));

function appearance() {
  const dark = !$("#light").checked;
  const solid = $("#solid").checked || $("#contrast").checked;
  root.dataset.mode = dark ? "dark" : "light";
  root.classList.toggle("contrast", $("#contrast").checked);
  $("#tint").disabled = solid;
  root.style.setProperty("--tint", (solid ? 100 : 28 + 0.72 * $("#tint").value) + "%");
  all("[data-theme]").forEach(b => b.setAttribute("aria-pressed", b.dataset.theme === root.dataset.mode));
  all("[data-color]").forEach(b => {
    const hex = token(b.dataset.color);
    b.querySelector("b").style.backgroundColor = hex;
    b.querySelector("code").textContent = hex.toUpperCase();
  });
}
all(".drawer input").forEach(control => control.addEventListener("input", appearance));
all("[data-theme]").forEach(b => b.onclick = () => {
  $("#light").checked = b.dataset.theme === "light";
  appearance();
});

const examples = {
  actions: ["Buttons and confirmation", "Prefer one primary action. Try Discard to inspect the safe default.",
    '<div class="example"><button class="primary" id="save">Save</button><button id="cancel">Cancel</button><button id="discard">Discard…</button><button disabled>Apply</button></div>',
    'button("Save", save, primary=True)\npage.form("Discard changes?", [], "Discard changes",\n          detail="Changes to Tide.txt will be lost.", destructive=True)',
    "actions"],
  forms: ["Preference rows", "Use switches for immediate changes. A checkbox records a pending option.",
    '<label>Automatic updates<input role="switch" type="checkbox" checked></label><label>Text size<select id="textSize"><option>Default</option><option>Large</option></select></label><label>Include hidden files<input type="checkbox"></label>',
    'page.section("Updates")\npage.toggle("Automatic updates", enabled, on_change)', "setting-row"],
  navigation: ["Pinned pages", "The selected page and keyboard focus remain distinct.",
    '<div class="example"><div class="segments" role="group" aria-label="Sample Hub pages"><button aria-pressed="true">Home</button><button aria-pressed="false">Help</button><button aria-pressed="false">About</button></div><output>Quick access</output></div>',
    'app.create_pages(window)\napp.stack.add_titled(home, "home", "Home")', "reflow"],
  feedback: ["Search and recovery", "Search these sample apps by name. Try an unmatched word and clear it to recover.",
    '<div class="example"><input type="search" placeholder="Search sample apps" aria-label="Search sample apps"><output></output></div>',
    'page.note("No microphone detected. Connect one and refresh.", "warning")', "feedback"],
  window: ["First use and dialogs", "A new Preview window has one clear way to start. Cancel returns to the empty state.",
    '<div class="example"><img width="64" alt="" src="' + icon("preview") + '"><strong>Open a picture or PDF</strong><button class="primary" id="choose">Choose file…</button><input hidden type="file" accept="image/*,application/pdf"><output></output></div>',
    'emptyState(row, "tidelight-preview", "Open a picture or PDF",\n           "Choose file…", open);', "dialogs"]
};
$("#confirm").onclose = event => message(event.target.returnValue === "discard" ? "Sample changes discarded." : "Changes kept.");
function renderPanel(name) {
  $("#message").textContent = "";
  all("[data-panel]").forEach(b => b.setAttribute("aria-pressed", b.dataset.panel === name));
  const [title, detail, controls, code, picture] = examples[name];
  $("#examples").innerHTML = '<div class="sheet spec"><h3>' + title + '</h3><p>' + detail + '</p>' + controls +
    '<pre></pre><a download href="specimens/' + picture + '.svg"><img alt="Download the ' + picture + ' diagram" src="specimens/' + picture + '.svg"></a></div>';
  $(".spec pre").textContent = code;
  const output = $(".spec output");
  if (name === "actions") {
    $("#save").onclick = () => message("Sample saved.");
    $("#cancel").onclick = () => message("Changes kept.");
    $("#discard").onclick = () => {
      $("#confirm").returnValue = "cancel";
      $("#confirm").showModal();
    };
  }
  if (name === "forms") $("#textSize").onchange = e => $(".spec").style.fontSize = e.target.selectedIndex ? "1.2rem" : "";
  if (name === "navigation") {
    const buttons = all(".spec button");
    buttons.forEach((b, i) => b.onclick = () => {
      buttons.forEach(s => s.setAttribute("aria-pressed", s === b));
      output.textContent = ["Quick access", "Keyboard shortcuts", "Tidelight OS 2.6 Beta 3"][i];
    });
  }
  if (name === "feedback") {
    const field = $(".spec input");
    field.oninput = () => {
      const results = ["Files", "Web", "Settings", "Text Editor", "Preview"].filter(s => s.toLowerCase().includes(field.value.trim().toLowerCase()));
      output.textContent = results.join(", ") || "No matching apps. Try another name.";
    };
    field.oninput();
  }
  if (name === "window") {
    const field = $(".spec input");
    $("#choose").onclick = () => field.click();
    field.onchange = () => output.textContent = field.files[0]?.name || "";
  }
}
all("[data-panel]").forEach(b => b.onclick = () => renderPanel(b.dataset.panel));
renderPanel("actions");

for (const name of ("ink muted paper sidebar surface field border edge button button_hover hover pressed accent accent_hover deep on_accent glow success warning error danger danger_hover danger_press header_start header_end shine inactive_top inactive_end tray tray_border tray_hover tray_checked").split(" ")) {
  const b = document.createElement("button");
  b.dataset.color = name;
  b.innerHTML = "<b></b>" + name + "<code></code>";
  b.onclick = async () => {
    const hex = token(name);
    try { await navigator.clipboard.writeText(hex); message("Copied " + hex); }
    catch { window.prompt("Copy this color", hex); }
  };
  $("#palette").append(b);
}
appearance();
function scale(container, group, names) {
  for (const name of names.split(" ")) {
    const value = token(group + "-" + name);
    const row = document.createElement("div");
    row.className = "row";
    const sample = group === "space" ? '<b style="height:12px;width:' + value + '"></b>' :
      group === "radius" ? '<b style="width:66px;height:36px;border-radius:' + value + '"></b>' : "";
    const label = name.replace("_", " ");
    row.innerHTML = "<span>" + label[0].toUpperCase() + label.slice(1) + "</span>" + sample + "<span>" + value + "</span>";
    if (group === "type_pt") row.firstChild.style.fontSize = value;
    $(container).append(row);
  }
}
scale("#type", "type_pt", "title body caption search keypad readout");
scale("#space", "space", "tight related inline group page section empty");
scale("#radius", "radius", "key control group window drawer dock pill");
scale("#motion", "motion_ms", "page hover dock drawer marker");

function asset(id, name, url) {
  const a = document.createElement("a"), img = new Image();
  a.href = img.src = url;
  a.download = url.split("/").pop();
  img.alt = "";
  a.append(img, name);
  $(id).append(a);
}
const appNames = {os:"Hub", notes:"Text Editor"};
for (const key of "os files applications web notes preview terminal software settings trash calculator screenshot updates orb".split(" ")) {
  asset("#apps", appNames[key] || key[0].toUpperCase()+key.slice(1), icon(key));
}
for (const key of "wave files controls applications calculator network notes offline preview screenshot search settings software terminal volume web".split(" ")) asset("#symbols",key,symbol(key));
for (const key of ["info","success","warning","error"]) asset("#status",key,statusIcon(key));
for (const key of "desktop documents download music pictures publicshare templates videos".split(" ")) asset("#places",key,share+"icons/Tidelight/scalable/places/folder-"+key+".svg");
for (const key of ["folder","user-home"]) asset("#places",key,share+"icons/Tidelight/scalable/places/"+key+".svg");
for (const key of ["application-pdf","text-plain","application-zip","text-csv","image-png","audio-x-generic","video-x-generic","text-markdown"]) asset("#types",key,share+"icons/Tidelight/scalable/mimetypes/"+key+".svg");
asset("#art","Prism","prism.svg");
asset("#art","Hub banner",share+"tidelight/current.svg");
for (const key of "actions controls corners dialogs feedback motion reflow setting-row surfaces".split(" ")) asset("#art",key,"specimens/"+key+".svg");
for (const [id, caption] of [
  ["dark", "Settings · Dark"], ["light", "Settings · Light"],
  ["files", "Files · Dark"], ["files-light", "Files · Light"],
  ["hub", "Hub and Dock"], ["launcher", "Applications"],
  ["control", "Control Center"]
]) asset("#iso",caption,"screenshots/iso/"+id+".png");
for (const [id, caption] of [
  ["settings-dark", "Settings · Dark"], ["settings-light", "Settings · Light"],
  ["control-center", "Control Center"], ["hub", "Hub and Dock"],
  ["files-dark", "Home folders"], ["files-light", "Documents and file types"]
]) asset("#artwork",caption,"screenshots/artwork/"+id+".png");
for (const mode of ["light","dark"]) asset("#screens", mode+" mode","screenshots/prototype-"+mode+".png");
