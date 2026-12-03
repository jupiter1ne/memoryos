function extractPageContext() {
  const selection = (window.getSelection ? window.getSelection().toString() : "").trim();
  const url = window.location.href || "";
  const title = document.title || "";
  let mediaMeta = null;

  const host = (window.location.hostname || "").toLowerCase();
  if (host.includes("youtube.com") || host === "youtu.be") {
    const titleEl =
      document.querySelector("h1.ytd-watch-metadata yt-formatted-string") ||
      document.querySelector("h1.title yt-formatted-string") ||
      document.querySelector("meta[name='title']");
    const channelEl =
      document.querySelector("#channel-name a") ||
      document.querySelector("ytd-channel-name a");
    const videoEl = document.querySelector("video");
    let timestamp = "";
    if (videoEl && Number.isFinite(videoEl.currentTime)) {
      const sec = Math.floor(videoEl.currentTime);
      const m = Math.floor(sec / 60);
      const s = sec % 60;
      timestamp = `${m}:${s < 10 ? "0" : ""}${s}`;
    }
    mediaMeta = {
      platform: "youtube",
      video_title: (titleEl ? (titleEl.textContent || titleEl.getAttribute("content") || "") : title).trim(),
      channel: (channelEl ? channelEl.textContent || "" : "").trim(),
      timestamp
    };
  }

  return { url, title, selection, media_meta: mediaMeta };
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg && msg.type === "JUPITER_GRAB_CONTEXT") {
    sendResponse(extractPageContext());
  }
  return false;
});
