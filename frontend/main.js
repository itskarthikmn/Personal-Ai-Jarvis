/**animation of text file that is for "Ask me Anything" */
$(document).ready(function () {

  eel.init()(); // gives time for expose bindings to load
  $(".text").textillate({
    loop: true,
    speed: 1500,
    sync: true,
    in: {
      effect: "bouneIn",
    },
    out: {
      effect: "bounceOut",
    },
  });
  /**animation of text file that is for "Hello, I am Your Assistant" */
  $(".siri-message").textillate({
    loop: true,
    sync: true,
    in: {
      effect: "fadeInUp",
      sync: true,
    },
    out: {
      effect: "fadeOutUp",
      sync: true,
    },
  });

  //siri wave annimation
  var siriWave = new SiriWave({
    container: document.getElementById("siri-container"),
    width: 940,
    style: "ios9",
    amplitude: "1",
    speed: "0.30",
    height: 200,
    autostart: true,
    waveColor: "#ff0000",
    waveOffset: 0,
    rippleEffect: true,
    rippleColor: "#ffffff",
  });

  /** Mic button function that helps when mic button is clicked it will turn on siri wave*/
  $("#MicBtn").click(function () {
    eel.play_assistant_sound();
    $("#Oval").attr("hidden", true);
    $("#SiriWave").attr("hidden", false);
    eel.takeAllCommands()()
  });

  function doc_keyUp(e) {
    // check for ctrl +K

    const locked = !$("#Start").attr("hidden");
    if (e.key === "k" && e.ctrlKey && !locked) {
      eel.play_assistant_sound();
      $("#Oval").attr("hidden", true);
      $("#SiriWave").attr("hidden", false);
      eel.takeAllCommands()()
    }
  }
  document.addEventListener("keyup", doc_keyUp, false);

  function PlayAssistant(message) {
    if (message != "") {
      $("#Oval").attr("hidden", true);
      $("#SiriWave").attr("hidden", false);
      eel.takeAllCommands(message);
      $("#chatbox").val("");
      $("#MicBtn").attr("hidden", false);
      $("#SendBtn").attr("hidden", true);
    } else {
      console.log("Empty message, nothing sent."); // Log if the message is empty
    }
  }

  function ShowHideButton(message) {
    if (message.length == 0) {
      $("#MicBtn").attr("hidden", false);
      $("#SendBtn").attr("hidden", true);
    } else {
      $("#MicBtn").attr("hidden", true);
      $("#SendBtn").attr("hidden", false);
    }
  }
  $("#chatbox").keyup(function () {
    let message = $("#chatbox").val();
    console.log("Current chatbox input: ", message); // Log input value for debugging
    ShowHideButton(message);
  });

  $("#SendBtn").click(function () {
    let message = $("#chatbox").val();
    PlayAssistant(message);
  });
  $("#chatbox").keypress(function (e) {
    key = e.which;
    if (key == 13) {
      let message = $("#chatbox").val();
      PlayAssistant(message);
    }
  });
  // text() keeps messages as plain text, so they can't add HTML to the page
  function addChatMessage(message, side, style) {
    if (message.trim() === "") return;
    const bubble = $("<div>").addClass(style).text(message);
    const row = $("<div>").addClass("row mb-4 justify-content-" + side);
    row.append($("<div>").addClass("width-size").append(bubble));

    const chatBox = document.getElementById("chat-canvas-body");
    $(chatBox).append(row);
    chatBox.scrollTop = chatBox.scrollHeight;
  }

  eel.expose(senderText);
  function senderText(message) {
    addChatMessage(message, "end", "sender_message");
  }

  eel.expose(receiverText);
  function receiverText(message) {
    addChatMessage(message, "start", "receiver_message");
  }
});
