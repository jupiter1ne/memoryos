const MENU_SELECTION_ID = "jupiter-ask-selection";
const MENU_PAGE_ID = "jupiter-send-page";

function registerMenus() {
  if (!chrome.contextMenus) return;
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: MENU_SELECTION_ID,
      title: "Ask Jupiter Studio about selection",
      contexts: ["selection"]
    });
    chrome.contextMenus.create({
      id: MENU_PAGE_ID,
      title: "Send page / YouTube to Jupiter Studio",
      contexts: ["page"]
    });
  });
}

chrome.runtime.onInstalled.addListener(() => {
  registerMenus();
  if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
    chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
  }
});

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  const payload = {
    url: info.pageUrl || (tab && tab.url) || "",
    title: (tab && tab.title) || "",
    selection: info.selectionText || "",
    mode: info.menuItemId === MENU_SELECTION_ID ? "ask" : "summarize",
    ts: Date.now()
  };
  await chrome.storage.local.set({ jupiterPendingContext: payload });
  if (chrome.sidePanel && chrome.sidePanel.open && tab && tab.windowId) {
    chrome.sidePanel.open({ windowId: tab.windowId }).catch(() => {});
  }
});
