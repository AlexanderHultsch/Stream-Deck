(function () {
  "use strict";

  var list = document.getElementById("list");
  var saveButton = document.getElementById("save");
  var dirtyNote = document.getElementById("dirty");
  var status = document.getElementById("status");

  var ACTIONS = [["launch", "Launch program"], ["keys", "Send keys to running program"]];
  var WINDOWS =[["normal", "Normal"], ["minimized", "Minimized"], ["maximized", "Maximized"]];
  var IF_RUNNING = [["focus", "Focus window"], ["new", "Start another"], ["nothing", "Do nothing"]];

  var SLOTS = 8;

  var buttons = [];
  var savedSnapshot = "[]";
  var iconStamp = Date.now();
  var nextUid = 1;
  var loaded = false;
  var saving = false;

  function pick(value, options, fallback) {
    for (var i = 0; i < options.length; i++) {
      if (options[i][0] === value) return value;
    }
    return fallback;
  }

  function fromServer(item) {
    item = item || {};
    return {
      uid: nextUid++,
      id: typeof item.id === "string" ? item.id : "",
      name: typeof item.name === "string" ? item.name : "",
      target: typeof item.target === "string" ? item.target : "",
      process: typeof item.process === "string" ? item.process : "",
      action: pick(item.action, ACTIONS, "launch"),
      keys: typeof item.keys === "string" ? item.keys : "",
      window: pick(item.window, WINDOWS, "normal"),
      ifRunning: pick(item.ifRunning, IF_RUNNING, "focus")
    };
  }

  function payloadOf(button) {
    if (!button) return null;
    var out = {};
    if (button.id) out.id = button.id;
    out.name = button.name;
    out.target = button.target;
    out.process = button.process;
    out.window = button.window;
    out.ifRunning = button.ifRunning;
    if (button.action === "keys") {
      out.action = "keys";
      out.keys = button.keys;
    }
    return out;
  }

  function snapshot() {
    return JSON.stringify(buttons.map(payloadOf));
  }

  function isDirty() {
    return loaded && snapshot() !== savedSnapshot;
  }

  function setStatus(text, kind) {
    status.textContent = text;
    status.className = kind || "";
  }

  function refreshDirty() {
    dirtyNote.hidden = !isDirty();
  }

  function touch() {
    if (status.className === "ok") setStatus("", "");
    refreshDirty();
  }

  function setButtons(items) {
    buttons = [];
    for (var i = 0; i < SLOTS; i++) {
      var item = items[i];
      buttons.push(item && typeof item === "object" ? fromServer(item) : null);
    }
    savedSnapshot = snapshot();
    iconStamp = Date.now();
  }

  function makeField(card, key, labelText, control, wide, help) {
    var field = document.createElement("div");
    field.className = "field" + (wide ? " wide" : "");
    var inputId = key + "-" + card.uid;
    var label = document.createElement("label");
    label.htmlFor = inputId;
    label.textContent = labelText;
    control.id = inputId;
    control.classList.add("f-" + key.toLowerCase());
    field.append(label, control);
    if (help) {
      var note = document.createElement("span");
      note.className = "help muted";
      note.id = inputId + "-help";
      note.textContent = help;
      control.setAttribute("aria-describedby", note.id);
      field.append(note);
    }
    return field;
  }

  function makeInput(button, key, attrs) {
    var input = document.createElement("input");
    input.type = "text";
    input.autocomplete = "off";
    input.spellcheck = false;
    for (var name in attrs) input.setAttribute(name, attrs[name]);
    input.value = button[key];
    input.addEventListener("input", function () {
      button[key] = input.value;
      touch();
    });
    return input;
  }

  function makeSelect(button, key, options) {
    var select = document.createElement("select");
    options.forEach(function (option) {
      var el = document.createElement("option");
      el.value = option[0];
      el.textContent = option[1];
      select.append(el);
    });
    select.value = button[key];
    select.addEventListener("change", function () {
      button[key] = select.value;
      touch();
    });
    return select;
  }

  function makeAction(text, className, onClick, disabled) {
    var el = document.createElement("button");
    el.type = "button";
    el.className = "btn " + className;
    el.textContent = text;
    el.disabled = disabled;
    el.addEventListener("click", onClick);
    return el;
  }

  function makeSlotTitle(index) {
    var title = document.createElement("h2");
    title.className = "slot-title";
    title.textContent = "Slot " + (index + 1);
    return title;
  }

  function makeMoveActions(index, label) {
    var up = makeAction("Move up", "btn-up", function () { move(index, -1, "btn-up"); }, index === 0);
    var down = makeAction("Move down", "btn-down", function () { move(index, 1, "btn-down"); },
      index === SLOTS - 1);
    up.setAttribute("aria-label", "Move " + label + " up");
    down.setAttribute("aria-label", "Move " + label + " down");
    return [up, down];
  }

  function makeEmptyCard(index) {
    var card = document.createElement("li");
    card.className = "card slot-empty";

    var head = document.createElement("div");
    head.className = "slot-head";
    var note = document.createElement("span");
    note.className = "muted";
    note.textContent = "Empty slot";
    head.append(makeSlotTitle(index), note);

    var actions = document.createElement("div");
    actions.className = "actions";
    var add = makeAction("Add button", "btn-add", function () { addAt(index); }, false);
    add.setAttribute("aria-label", "Add button to slot " + (index + 1));
    actions.append(add);
    actions.append.apply(actions, makeMoveActions(index, "slot " + (index + 1)));

    card.append(head, actions);
    return card;
  }

  function makeCard(button, index) {
    if (!button) return makeEmptyCard(index);
    var card = document.createElement("li");
    card.className = "card";

    var side = document.createElement("div");
    side.className = "side";
    var icon;
    if (button.id) {
      icon = document.createElement("img");
      icon.src = "/Stream_Deck/api/icon/" + encodeURIComponent(button.id) + "?t=" + iconStamp;
    } else {
      icon = document.createElement("div");
      icon.classList.add("icon-ph");
    }
    icon.classList.add("icon");
    icon.setAttribute("aria-hidden", "true");
    if (button.id) icon.alt = "";
    side.append(icon);
    if (button.id) {
      var idLine = document.createElement("div");
      idLine.className = "id muted";
      idLine.title = "Logo: drop logos/" + button.id + ".png to override";
      var code = document.createElement("code");
      code.textContent = button.id;
      idLine.append(code);
      side.append(idLine);
    }

    var actionSelect = makeSelect(button, "action", ACTIONS);
    var keysField = makeField(button, "keys", "Keys",
      makeInput(button, "keys", { placeholder: "win+shift+left" }), true,
      "Sent only while the process is running. Modifiers ctrl, shift, alt, win plus one key");
    var windowField = makeField(button, "window", "Window",
      makeSelect(button, "window", WINDOWS), false);
    var ifRunningField = makeField(button, "ifRunning", "If already running",
      makeSelect(button, "ifRunning", IF_RUNNING), false);
    function syncKindFields() {
      keysField.hidden = button.action !== "keys";
      windowField.hidden = ifRunningField.hidden = button.action === "keys";
    }
    actionSelect.addEventListener("change", syncKindFields);
    syncKindFields();

    var fields = document.createElement("div");
    fields.className = "fields";
    fields.append(
      makeField(button, "name", "Name",
        makeInput(button, "name", { maxlength: "40" }), true),
      makeField(button, "action", "Action", actionSelect, false),
      makeField(button, "target", "Target",
        makeInput(button, "target", {
          placeholder: "C:\\Program Files\\App\\App.exe or steam://open/main"
        }), true, "Program path or URI"),
      makeField(button, "process", "Process",
        makeInput(button, "process", { placeholder: "auto from .exe path" }), true,
        "Process name used to check if the app is running; needed for URI targets"),
      keysField,
      windowField,
      ifRunningField
    );

    var actions = document.createElement("div");
    actions.className = "actions";
    var label = button.name || "slot " + (index + 1);
    var del = makeAction("Delete", "btn-delete danger", function () { remove(index); }, false);
    del.setAttribute("aria-label", "Delete " + label);
    actions.append.apply(actions, makeMoveActions(index, label));
    actions.append(del);

    card.append(makeSlotTitle(index), side, fields, actions);
    return card;
  }

  function render() {
    if (!buttons.length) {
      var empty = document.createElement("li");
      empty.className = "empty muted";
      empty.textContent = "Loading…";
      list.replaceChildren(empty);
    } else {
      list.replaceChildren.apply(list, buttons.map(makeCard));
    }
    refreshDirty();
  }

  function focusIn(index, selector) {
    var card = list.children[index];
    var target = card && card.querySelector(selector);
    if (target && target.disabled) target = null;
    if (target) target.focus();
    return !!target;
  }

  function move(from, delta, selector) {
    var to = from + delta;
    if (to < 0 || to >= SLOTS) return;
    var moved = buttons[from];
    buttons[from] = buttons[to];
    buttons[to] = moved;
    render();
    touch();
    if (!focusIn(to, "." + selector)) focusIn(to, delta < 0 ? ".btn-down" : ".btn-up");
  }

  function remove(index) {
    buttons[index] = null;
    render();
    touch();
    focusIn(index, ".btn-add");
  }

  function addAt(index) {
    if (!loaded || saving || buttons[index]) return;
    buttons[index] = fromServer();
    render();
    touch();
    focusIn(index, ".f-name");
  }

  function save() {
    if (!loaded || saving) return;
    saving = true;
    list.inert = true;
    setStatus("", "");
    var failed = function (message) {
      setStatus(message, "err");
    };
    fetch("/Stream_Deck/api/buttons", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ buttons: buttons.map(payloadOf) })
    })
      .then(function (res) {
        return res.json().catch(function () { return null; }).then(function (data) {
          if (res.status === 403) {
            failed("Editing is only possible on the PC itself (localhost).");
          } else if (res.ok && data && data.ok === true && Array.isArray(data.buttons)) {
            setButtons(data.buttons);
            render();
            setStatus("Saved", "ok");
          } else {
            failed(data && data.message ? String(data.message) : "Save failed (HTTP " + res.status + ")");
          }
        });
      })
      .catch(function () {
        failed("Can't reach the server");
      })
      .then(function () {
        saving = false;
        list.inert = false;
        refreshDirty();
      });
  }

  function load() {
    fetch("/Stream_Deck/api/buttons", { cache: "no-store" })
      .then(function (res) {
        if (!res.ok) throw new Error("bad status");
        return res.json();
      })
      .then(function (data) {
        setButtons(Array.isArray(data.buttons) ? data.buttons : []);
        loaded = true;
        saveButton.disabled = false;
        render();
      })
      .catch(function () {
        list.replaceChildren();
        setStatus("Can't reach the server", "err");
      });
  }

  saveButton.addEventListener("click", save);
  window.addEventListener("beforeunload", function (event) {
    if (!isDirty()) return;
    event.preventDefault();
    event.returnValue = "";
  });
  render();
  load();
})();
