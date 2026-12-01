// Lets pages tell the layout that the unread notification count changed
// (e.g. after marking notifications read) so the sidebar badge refreshes.
const EVENT = "notifications:changed";

export const notifyNotificationsChanged = () => window.dispatchEvent(new Event(EVENT));

export const onNotificationsChanged = (handler) => {
  window.addEventListener(EVENT, handler);
  return () => window.removeEventListener(EVENT, handler);
};
