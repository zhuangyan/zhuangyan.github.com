// 移动端导航折叠（替代 bootstrap.js，避免全站加载 jQuery/Bootstrap JS）
(function () {
  function initNav() {
    var toggle = document.querySelector('.navbar-toggle');
    var selector = toggle && toggle.getAttribute('data-target');
    var target = selector ? document.querySelector(selector) : null;
    if (!toggle || !target) return;

    toggle.setAttribute('aria-expanded', 'false');

    toggle.addEventListener('click', function () {
      var open = target.classList.toggle('in');
      target.classList.toggle('collapse', !open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });

    // 移动端点击导航项后自动收起菜单
    target.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('a') && window.innerWidth < 768) {
        target.classList.remove('in');
        target.classList.add('collapse');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initNav);
  } else {
    initNav();
  }
})();
