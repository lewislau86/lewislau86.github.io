// The reader is a static VitePress snapshot. Add the link after Vue hydrates,
// then restore it when navigating from a page that has no sidebar.
window.addEventListener('load', () => {
  const app = document.getElementById('app')
  const link = document.createElement('a')
  link.className = 'reading-link sidebar-home-link'
  link.href = '/'
  link.target = '_self'
  const icon = document.createElement('span')
  icon.setAttribute('aria-hidden', 'true')
  icon.textContent = '←'
  link.append(icon, ' 返回知识库首页')

  function addHomeLink() {
    const sidebar = document.getElementById('VPSidebarNav')
    if (sidebar && link.parentElement !== sidebar) {
      sidebar.querySelector('#sidebar-aria-label').after(link)
    }
  }

  function waitForReader() {
    // VitePress fetches the initial page module before mounting its Vue app.
    if (!app.__vue_app__) {
      requestAnimationFrame(waitForReader)
      return
    }
    addHomeLink()
    new MutationObserver(addHomeLink).observe(app, { childList: true, subtree: true })
  }

  waitForReader()
}, { once: true })
