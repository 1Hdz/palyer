/* 球队管理系统 · 公共交互（弹窗 CRUD + Ajax + 局部刷新） */
(function () {
  'use strict';

  function csrfToken() {
    var input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (input && input.value) return input.value;
    var match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : '';
  }

  function toast(message, kind) {
    var box = document.getElementById('toastBox');
    if (!box) return;
    var el = document.createElement('div');
    el.className = 'toast ' + (kind || '');
    el.textContent = message;
    box.appendChild(el);
    setTimeout(function () {
      el.style.transition = 'opacity .2s';
      el.style.opacity = '0';
      setTimeout(function () { el.remove(); }, 220);
    }, 2800);
  }
  window.toast = toast;

  function request(url, options) {
    options = options || {};
    return fetch(url, options).then(function (resp) {
      var type = resp.headers.get('content-type') || '';
      if (type.indexOf('application/json') === -1) {
        if (resp.status === 403) {
          return { status: false, message: '没有权限或登录状态已失效，请重新登录', error: {} };
        }
        return { status: false, message: '服务器返回异常（HTTP ' + resp.status + '）', error: {} };
      }
      return resp.json();
    }).catch(function () {
      return { status: false, message: '网络异常，请稍后重试', error: {} };
    });
  }

  function updateStats(data) {
    if (!data) return;
    var map = {
      player_total: 'statPlayerTotal',
      player_value: 'statPlayerValue',
      player_injury: 'statPlayerInjury'
    };
    Object.keys(map).forEach(function (key) {
      if (data[key] === undefined) return;
      var el = document.getElementById(map[key]);
      if (el) el.textContent = data[key];
    });
  }
  window.updateStats = updateStats;

  function postForm(url, formData) {
    return request(url, {
      method: 'POST',
      headers: { 'X-CSRFToken': csrfToken() },
      body: formData
    });
  }
  window.postForm = postForm;

  /* ---------------------------------------------------------------- 弹窗 */
  var modal = document.getElementById('modalMask');
  var form = document.getElementById('editForm');

  function openModal(title) {
    if (!modal) return;
    var titleEl = document.getElementById('modalTitle');
    if (titleEl && title) titleEl.textContent = title;
    modal.classList.add('is-open');
    document.body.style.overflow = 'hidden';
  }

  function closeModal() {
    if (!modal) return;
    modal.classList.remove('is-open');
    document.body.style.overflow = '';
  }
  window.closeModal = closeModal;
  window.openModal = openModal;

  function clearErrors() {
    if (!form) return;
    form.querySelectorAll('.field').forEach(function (field) {
      field.classList.remove('has-err');
      var err = field.querySelector('.err');
      if (err) err.textContent = '';
    });
  }

  function showErrors(errors) {
    if (!form || !errors) return;
    Object.keys(errors).forEach(function (key) {
      var messages = errors[key];
      var text = Array.isArray(messages) ? messages.join('；') : String(messages);
      var field = form.querySelector('.field[data-field="' + key + '"]');
      if (field) {
        field.classList.add('has-err');
        var err = field.querySelector('.err');
        if (err) err.textContent = text;
      } else {
        toast(text, 'bad');
      }
    });
  }

  function clearForm() {
    if (!form) return;
    form.reset();
    clearErrors();
    var preview = form.querySelector('.preview img');
    if (preview) { preview.style.display = 'none'; preview.removeAttribute('src'); }
  }

  function fillForm(data) {
    if (!form) return;
    Object.keys(data).forEach(function (key) {
      var el = form.querySelector('[name="' + key + '"]');
      if (!el) return;
      if (el.type === 'checkbox') {
        el.checked = !!data[key];
      } else if (el.multiple) {
        var values = Array.isArray(data[key]) ? data[key].map(String) : [String(data[key])];
        Array.from(el.options).forEach(function (opt) { opt.selected = values.indexOf(opt.value) !== -1; });
      } else {
        el.value = data[key] === null || data[key] === undefined ? '' : data[key];
      }
    });
  }

  function setFormAction(url) {
    if (form) form.setAttribute('action', url);
  }

  /* 点击：新增 / 编辑 / 删除 / 关闭 */
  document.addEventListener('click', function (event) {
    var addBtn = event.target.closest('.js-add');
    if (addBtn) {
      event.preventDefault();
      if (!form) return;
      clearForm();
      setFormAction(addBtn.dataset.url);
      if (addBtn.dataset.defaults) {
        try { fillForm(JSON.parse(addBtn.dataset.defaults)); } catch (e) { /* ignore */ }
      }
      openModal(addBtn.dataset.title || '新增');
      return;
    }

    var editBtn = event.target.closest('.js-edit');
    if (editBtn) {
      event.preventDefault();
      if (!form) return;
      clearForm();
      request(editBtn.dataset.detail).then(function (resp) {
        if (!resp.status) { toast(resp.message || '数据加载失败', 'bad'); return; }
        fillForm(resp.data || {});
        setFormAction(editBtn.dataset.url);
        openModal(editBtn.dataset.title || '编辑');
        var logo = resp.data && (resp.data.logo_url || resp.data.avatar_url);
        var preview = form.querySelector('.preview img');
        if (preview && logo) { preview.src = logo; preview.style.display = 'inline-block'; }
      });
      return;
    }

    var delBtn = event.target.closest('.js-del');
    if (delBtn) {
      event.preventDefault();
      confirmDialog(delBtn.dataset.message || '确认删除这条记录？删除后不可恢复。').then(function (yes) {
        if (!yes) return;
        var fd = new FormData();
        postForm(delBtn.dataset.url, fd).then(function (resp) {
          toast(resp.message || (resp.status ? '已删除' : '删除失败'), resp.status ? 'ok' : 'bad');
          if (resp.status) { updateStats(resp.data); refreshList(); }
        });
      });
      return;
    }

    if (event.target.closest('[data-close]')) { closeModal(); }
    if (modal && event.target === modal) { closeModal(); }
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') closeModal();
  });

  /* 表单提交：统一 Ajax，字段级错误回填 */
  if (form) {
    form.addEventListener('submit', function (event) {
      event.preventDefault();
      var submitBtn = form.querySelector('[type="submit"]');
      var action = form.getAttribute('action');
      if (!action) { toast('未配置提交地址', 'bad'); return; }
      clearErrors();
      if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = '保存中…'; }
      postForm(action, new FormData(form)).then(function (resp) {
        if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = '保存'; }
        if (resp.status) {
          toast(resp.message || '保存成功', 'ok');
          closeModal();
          updateStats(resp.data);
          refreshList();
        } else {
          showErrors(resp.error);
          toast(resp.message || '保存失败，请检查表单', 'bad');
        }
      });
    });
  }

  /* 图片即时预览 */
  if (form) {
    form.addEventListener('change', function (event) {
      var input = event.target;
      if (input.type !== 'file' || !input.files || !input.files[0]) return;
      var preview = form.querySelector('.preview img');
      if (!preview) return;
      var file = input.files[0];
      if (!/^image\//.test(file.type)) return;
      var reader = new FileReader();
      reader.onload = function (ev) { preview.src = ev.target.result; preview.style.display = 'inline-block'; };
      reader.readAsDataURL(file);
    });
  }

  /* 确认框 */
  function confirmDialog(message) {
    return new Promise(function (resolve) {
      var mask = document.createElement('div');
      mask.className = 'confirm-mask';
      mask.innerHTML = '<div class="confirm-box"><h4>操作确认</h4><p></p>' +
        '<div class="confirm-actions"><button class="btn btn-ghost" data-no>取消</button>' +
        '<button class="btn btn-danger" data-yes>确认删除</button></div></div>';
      mask.querySelector('p').textContent = message;
      document.body.appendChild(mask);
      function done(value) { mask.remove(); resolve(value); }
      mask.querySelector('[data-no]').onclick = function () { done(false); };
      mask.querySelector('[data-yes]').onclick = function () { done(true); };
      mask.onclick = function (e) { if (e.target === mask) done(false); };
    });
  }

  /* ---------------------------------------------------------------- 列表局部刷新 */
  function refreshList() {
    var area = document.getElementById('listArea');
    if (!area) return;
    var params = new URLSearchParams(location.search);
    params.delete('partial');
    params.set('partial', '1');
    fetch(location.pathname + '?' + params.toString(), { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
      .then(function (resp) { return resp.text(); })
      .then(function (html) {
        area.innerHTML = html;
        bindPager();
      });
  }
  window.refreshList = refreshList;

  function loadList(url) {
    var target = new URL(url, location.origin);
    target.searchParams.set('partial', '1');
    fetch(target.pathname + '?' + target.searchParams.toString())
      .then(function (resp) { return resp.text(); })
      .then(function (html) {
        var area = document.getElementById('listArea');
        if (!area) return;
        area.innerHTML = html;
        bindPager();
        target.searchParams.delete('partial');
        history.replaceState(null, '', target.pathname + (target.search ? '?' + target.searchParams.toString() : ''));
      });
  }
  window.loadList = loadList;

  function bindPager() {
    /* 页码点击：Ajax 局部翻页，保留搜索条件（事件委托已处理，此处无需重复绑定） */
  }

  document.addEventListener('click', function (event) {
    var pagerLink = event.target.closest('#listArea .pager a');
    if (!pagerLink) return;
    var href = pagerLink.getAttribute('href') || '';
    if (href.charAt(0) === '?') {
      event.preventDefault();
      loadList(location.pathname + href);
    }
  });

  document.addEventListener('submit', function (event) {
    var jump = event.target.closest('#listArea .pg-jump');
    if (!jump) return;
    event.preventDefault();
    var params = new URLSearchParams(new FormData(jump));
    loadList(location.pathname + '?' + params.toString());
  });

  var searchForm = document.getElementById('searchForm');
  if (searchForm) {
    searchForm.addEventListener('submit', function (event) {
      event.preventDefault();
      var params = new URLSearchParams(new FormData(searchForm));
      params.delete('partial');
      ['q', 'position', 'status', 'level', 'severity', 'month', 'category', 'zone', 'foot', 'tournament'].forEach(function (key) {
        if (params.get(key) === '') params.delete(key);
      });
      loadList(location.pathname + '?' + params.toString());
    });
  }

  var resetBtn = document.getElementById('btnReset');
  if (resetBtn) {
    resetBtn.addEventListener('click', function () {
      if (searchForm) searchForm.reset();
      loadList(location.pathname);
    });
  }
})();
