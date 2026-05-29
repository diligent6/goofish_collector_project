let notificationInstance = null

export function setNotificationInstance(instance) {
  notificationInstance = instance
}

export function notify(type, message) {
  if (!notificationInstance) {
    console.warn('Notification instance not set')
    return
  }
  notificationInstance[type](message)
}

export function success(message) {
  notify('success', message)
}

export function error(message) {
  notify('error', message)
}

export function warning(message) {
  notify('warning', message)
}

export function info(message) {
  notify('info', message)
}
