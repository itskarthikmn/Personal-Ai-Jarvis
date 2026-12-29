// ✅ Expose to Python at top-level (not inside event listeners)
eel.expose(hideLoader);
function hideLoader() {
  $("#Loader").attr("hidden", true);
  $("#FaceAuth").attr("hidden", false);
}

eel.expose(hideFaceAuth);
function hideFaceAuth() {
  console.log("✅ hideFaceAuth() triggered");
  $("#FaceAuth").attr("hidden", true);
  $("#FaceAuthSuccess").attr("hidden", false);
}


eel.expose(hideFaceAuthSuccess);
function hideFaceAuthSuccess() {
  $("#FaceAuthSuccess").attr("hidden", true);
  $("#HelloGreet").attr("hidden", false);
}

eel.expose(hideStart);
function hideStart() {
  $("#Start").attr("hidden", true);
  setTimeout(function () {
    $("#Oval").addClass("animate__animated animate__zoomIn");
  }, 1000);
  setTimeout(function () {
    $("#Oval").attr("hidden", false);
  }, 1000);
}

eel.expose(ShowHood);
function ShowHood() {
  $("#Oval").attr("hidden", false);
  $("#SiriWave").attr("hidden", true);
}

// show a status message on the lock screen and on the main screen
let messageTimer;
eel.expose(showJarvisMessage);
function showJarvisMessage(message) {
  clearTimeout(messageTimer);
  $("#lock-message, #listen-status").text(message);
  $("#jarvis-response").text(message).css("opacity", 1);
  messageTimer = setTimeout(() => $("#jarvis-response").css("opacity", 0), 3000);
}

// offered when face unlock fails
eel.expose(showRetry);
function showRetry() {
  $("#RetryBtn").attr("hidden", false);
}

$("#RetryBtn").click(function () {
  $("#RetryBtn").attr("hidden", true);
  eel.init()();
});
