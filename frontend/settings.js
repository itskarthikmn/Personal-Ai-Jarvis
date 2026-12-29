// settings screen, opened with the gear button
$(function () {
  const ENTRY_LISTS = {
    contacts: { empty: "No contacts yet" },
    apps: { empty: "No apps yet" },
    sites: { empty: "No websites yet" },
    reminders: { empty: "No reminders. Try: remind me at 6 pm to call mom" },
    notes: { empty: "No notes. Try: take a note buy milk" },
  };

  function say(message, isError) {
    $("#settings-message").text(message).toggleClass("text-danger", !!isError).toggleClass("text-info", !isError);
  }

  // options is a list of [value, label]
  function fillSelect(id, options, chosen) {
    const select = $(id).empty();
    options.forEach(([value, label]) => select.append($("<option>").val(value).text(label)));
    select.val(String(chosen));
  }

  function fillList(kind, entries) {
    const list = $("#list-" + kind).empty();
    if (entries.length === 0) {
      list.append($("<li>").addClass("settings-empty").text(ENTRY_LISTS[kind].empty));
    }
    entries.forEach((entry) => {
      const text = $("<div>").addClass("settings-entry");
      text.append($("<div>").text(entry.name), $("<small>").text(entry.value));
      const remove = $("<button>")
        .addClass("btn btn-sm btn-outline-danger")
        .attr({ type: "button", "aria-label": "Delete " + entry.name })
        .append($("<i>").addClass("bi bi-trash"));
      remove.click(() => change(eel.delete_entry(kind, entry.id), entry.name + " deleted"));
      list.append($("<li>").append(text, remove));
    });
  }

  async function refresh() {
    const data = await eel.get_settings()();
    if (data.error) {
      say(data.error, true);
      return;
    }
    fillSelect("#set-voice", [["", "Default"]].concat(data.voices.map((v) => [v, v])), data.values.voice);
    fillSelect("#set-language", Object.entries(data.languages), data.values.language);
    fillSelect("#set-face", Object.entries(data.face_limits), data.values.face_limit);
    $("#set-city").val(data.values.city);
    $("#pin-state").text(data.has_pin ? "A PIN is set." : "No PIN is set.");
    $("#PinRemove").attr("hidden", !data.has_pin);
    Object.keys(ENTRY_LISTS).forEach((kind) => fillList(kind, data.lists[kind]));
  }

  // run a change, show the result, then reload the lists. Returns true when it worked
  async function change(call, message) {
    const result = await call();
    if (result && result.error) {
      say(result.error, true);
      return false;
    }
    await refresh();
    say(message);
    return true;
  }

  document.getElementById("settingsPanel").addEventListener("show.bs.offcanvas", () => {
    say("");
    refresh();
  });

  $("#GeneralForm").submit((e) => {
    e.preventDefault();
    const values = {
      voice: $("#set-voice").val(),
      language: $("#set-language").val(),
      face_limit: Number($("#set-face").val()),
      city: $("#set-city").val(),
    };
    change(eel.save_settings(values), "Settings saved");
  });

  $("#PinForm").submit(async (e) => {
    e.preventDefault();
    const pin = $("#set-pin").val();
    if (pin === "") {
      say("Type a PIN first", true);
      return;
    }
    if (await change(eel.save_pin(pin), "PIN saved")) $("#set-pin").val("");
  });
  $("#PinRemove").click(() => change(eel.save_pin(""), "PIN removed"));

  $(".add-form").submit(async function (e) {
    e.preventDefault();
    const [name, value] = $(this).find("input").map((_, box) => box.value).get();
    if (await change(eel.add_entry($(this).data("kind"), name, value), name + " added")) this.reset();
  });
});
