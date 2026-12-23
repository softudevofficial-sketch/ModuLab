/* ==========================================================================
   ModuLab · Panel de Administración · Interacciones
   ========================================================================== */
(function () {
    'use strict';

    var root = document.documentElement;
    var DESKTOP_QUERY = window.matchMedia('(min-width: 1024px)');
    var FORMS_QUERY = window.matchMedia('(min-width: 992px)');

    function $(selector, scope) {
        return (scope || document).querySelector(selector);
    }

    function $$(selector, scope) {
        return Array.prototype.slice.call((scope || document).querySelectorAll(selector));
    }

    /* ---------- Tema claro / oscuro ---------- */
    function getTheme() {
        return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    }

    function applyTheme(theme) {
        var next = theme === 'dark' ? 'dark' : 'light';
        root.setAttribute('data-theme', next);
        try {
            localStorage.setItem('theme', next);
        } catch (err) { /* almacenamiento no disponible */ }

        $$('[data-theme-toggle]').forEach(function (btn) {
            var icon = $('[data-theme-icon]', btn);
            if (icon) {
                icon.classList.toggle('bi-sun', next === 'dark');
                icon.classList.toggle('bi-moon-stars', next !== 'dark');
            }
            var label = next === 'dark' ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro';
            btn.setAttribute('aria-label', label);
            btn.setAttribute('title', label);
            btn.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
        });

        var meta = $('meta[name="theme-color"]');
        if (meta) {
            meta.setAttribute('content', next === 'dark' ? '#080c0b' : '#ffffff');
        }
    }

    $$('[data-theme-toggle]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            applyTheme(getTheme() === 'dark' ? 'light' : 'dark');
        });
    });
    applyTheme(getTheme());

    /* ---------- Sidebar: rail colapsado (escritorio) ---------- */
    var collapseBtn = $('#sidebar-collapse-btn');

    function setSidebarCollapsed(collapsed) {
        root.setAttribute('data-sidebar', collapsed ? 'collapsed' : 'expanded');
        try {
            localStorage.setItem('ml-admin-sidebar', collapsed ? 'collapsed' : 'expanded');
        } catch (err) { /* sin almacenamiento */ }
        if (collapseBtn) {
            var label = collapsed ? 'Expandir menú lateral' : 'Contraer menú lateral';
            collapseBtn.setAttribute('aria-label', label);
            collapseBtn.setAttribute('title', label);
            collapseBtn.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
        }
    }

    if (collapseBtn) {
        collapseBtn.addEventListener('click', function () {
            setSidebarCollapsed(root.getAttribute('data-sidebar') !== 'collapsed');
        });
        setSidebarCollapsed(root.getAttribute('data-sidebar') === 'collapsed');
    }

    /* ---------- Sidebar: drawer móvil ---------- */
    var menuBtn = $('#mobile-menu-btn');
    var sidebar = $('#sidebar');
    var overlay = $('#sidebar-overlay');

    function isDrawerOpen() {
        return document.body.classList.contains('sidebar-open');
    }

    function openDrawer() {
        document.body.classList.add('sidebar-open');
        if (menuBtn) {
            menuBtn.setAttribute('aria-expanded', 'true');
        }
        var firstLink = sidebar ? $('.nav-item', sidebar) : null;
        if (firstLink) {
            window.setTimeout(function () { firstLink.focus(); }, 120);
        }
    }

    function closeDrawer(returnFocus) {
        if (!isDrawerOpen()) {
            return;
        }
        document.body.classList.remove('sidebar-open');
        if (menuBtn) {
            menuBtn.setAttribute('aria-expanded', 'false');
            if (returnFocus) {
                menuBtn.focus();
            }
        }
    }

    if (menuBtn) {
        menuBtn.addEventListener('click', function () {
            if (isDrawerOpen()) {
                closeDrawer(true);
            } else {
                openDrawer();
            }
        });
    }
    if (overlay) {
        overlay.addEventListener('click', function () { closeDrawer(true); });
    }
    if (sidebar) {
        sidebar.addEventListener('click', function (event) {
            var link = event.target.closest ? event.target.closest('a.nav-item') : null;
            if (link && !DESKTOP_QUERY.matches) {
                closeDrawer(false);
            }
        });
    }

    /* ---------- Búsqueda móvil en la barra superior ---------- */
    var topbar = $('.topbar');
    var mobileSearchBtn = $('#mobile-search-btn');
    var topbarSearchInput = $('#topbarSearchInput');

    function closeMobileSearch() {
        if (topbar) {
            topbar.classList.remove('search-open');
        }
        if (mobileSearchBtn) {
            mobileSearchBtn.setAttribute('aria-expanded', 'false');
        }
    }

    if (mobileSearchBtn && topbar) {
        mobileSearchBtn.addEventListener('click', function (event) {
            event.stopPropagation();
            var willOpen = !topbar.classList.contains('search-open');
            topbar.classList.toggle('search-open', willOpen);
            mobileSearchBtn.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
            if (willOpen && topbarSearchInput) {
                window.setTimeout(function () { topbarSearchInput.focus(); }, 30);
            }
        });

        document.addEventListener('click', function (event) {
            if (!topbar.classList.contains('search-open')) {
                return;
            }
            if (topbar.contains(event.target)) {
                return;
            }
            closeMobileSearch();
        });
    }

    /* Atajo: "/" enfoca la búsqueda superior */
    document.addEventListener('keydown', function (event) {
        if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey) {
            return;
        }
        var target = event.target;
        var tag = target && target.tagName ? target.tagName.toLowerCase() : '';
        if (tag === 'input' || tag === 'textarea' || tag === 'select' || (target && target.isContentEditable)) {
            return;
        }
        if (!topbarSearchInput) {
            return;
        }
        event.preventDefault();
        if (!FORMS_QUERY.matches && topbar) {
            topbar.classList.add('search-open');
            if (mobileSearchBtn) {
                mobileSearchBtn.setAttribute('aria-expanded', 'true');
            }
        }
        topbarSearchInput.focus();
        topbarSearchInput.select();
    });

    /* Escape: cierra drawer, búsqueda móvil o dropdowns abiertos */
    document.addEventListener('keydown', function (event) {
        if (event.key !== 'Escape') {
            return;
        }
        if (isDrawerOpen()) {
            closeDrawer(true);
            return;
        }
        if (topbar && topbar.classList.contains('search-open')) {
            closeMobileSearch();
            if (mobileSearchBtn) {
                mobileSearchBtn.focus();
            }
            return;
        }
        var openMenu = $('.dropdown-menu.show');
        if (openMenu) {
            var toggle = openMenu.previousElementSibling;
            if (toggle && window.bootstrap && bootstrap.Dropdown) {
                bootstrap.Dropdown.getOrCreateInstance(toggle).hide();
                toggle.focus();
            }
        }
    });

    if (DESKTOP_QUERY.addEventListener) {
        DESKTOP_QUERY.addEventListener('change', function (event) {
            if (event.matches) {
                closeDrawer(false);
                closeMobileSearch();
            }
        });
    }

    /* ---------- Toasts (mensajes flash) ---------- */
    function dismissToast(el) {
        if (!el || el.classList.contains('is-leaving')) {
            return;
        }
        if (el._hideTimer) {
            window.clearTimeout(el._hideTimer);
        }
        el.classList.add('is-leaving');
        var removed = false;
        function remove() {
            if (removed) {
                return;
            }
            removed = true;
            if (el.parentNode) {
                el.parentNode.removeChild(el);
            }
        }
        el.addEventListener('animationend', remove, { once: true });
        window.setTimeout(remove, 320);
    }

    function bindToast(el) {
        var closeBtn = $('.toast-close', el);
        if (closeBtn) {
            closeBtn.addEventListener('click', function () { dismissToast(el); });
        }
        var delay = parseInt(el.getAttribute('data-autohide') || '0', 10);
        if (delay > 0) {
            var startTimer = function () {
                if (el._hideTimer) {
                    window.clearTimeout(el._hideTimer);
                }
                el._hideTimer = window.setTimeout(function () { dismissToast(el); }, delay);
            };
            var stopTimer = function () {
                if (el._hideTimer) {
                    window.clearTimeout(el._hideTimer);
                }
            };
            startTimer();
            el.addEventListener('mouseenter', stopTimer);
            el.addEventListener('mouseleave', startTimer);
            el.addEventListener('focusin', stopTimer);
            el.addEventListener('focusout', startTimer);
        }
    }

    $$('.toast-item').forEach(bindToast);

    var TOAST_ICONS = {
        success: 'bi-check-circle-fill',
        danger: 'bi-exclamation-octagon-fill',
        warning: 'bi-exclamation-triangle-fill',
        info: 'bi-info-circle-fill'
    };

    function mlToast(message, type) {
        var stack = $('#toastStack');
        if (!stack) {
            return;
        }
        var toastType = TOAST_ICONS[type] ? type : 'info';
        var el = document.createElement('div');
        el.className = 'toast-item is-' + toastType;
        el.setAttribute('role', type === 'danger' ? 'alert' : 'status');
        el.setAttribute('data-autohide', '6000');

        var icon = document.createElement('span');
        icon.className = 'toast-icon';
        var iconInner = document.createElement('i');
        iconInner.className = 'bi ' + TOAST_ICONS[toastType];
        icon.appendChild(iconInner);

        var text = document.createElement('div');
        text.className = 'toast-msg';
        text.textContent = message;

        var close = document.createElement('button');
        close.type = 'button';
        close.className = 'toast-close';
        close.setAttribute('aria-label', 'Cerrar notificación');
        var closeIcon = document.createElement('i');
        closeIcon.className = 'bi bi-x-lg';
        close.appendChild(closeIcon);

        el.appendChild(icon);
        el.appendChild(text);
        el.appendChild(close);
        stack.appendChild(el);
        bindToast(el);
    }

    window.mlToast = mlToast;

    /* ---------- Notificaciones (AJAX) ---------- */
    function getCookie(name) {
        var match = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
        return match ? decodeURIComponent(match[1]) : '';
    }

    function csrfToken() {
        var input = $('input[name="csrfmiddlewaretoken"]');
        if (input && input.value) {
            return input.value;
        }
        return getCookie('csrftoken');
    }

    var EMPTY_NOTIF_HTML = '' +
        '<div class="notif-empty" data-notif-empty>' +
        '<i class="bi bi-check-circle"></i>' +
        '<strong>Todo al día</strong>' +
        '<span>No hay actividad reciente por ahora.</span>' +
        '</div>';

    function updateNotifUI(remaining) {
        var list = $('[data-notif-list]');
        var countEl = $('[data-notif-count]');
        var dot = $('[data-notif-dot]');
        var foot = $('[data-notif-foot]');
        var itemsLeft = list ? list.querySelectorAll('.notif-item').length : 0;
        var totalLeft = typeof remaining === 'number' ? remaining : itemsLeft;

        if (countEl) {
            if (totalLeft > 0) {
                countEl.textContent = totalLeft + (totalLeft === 1 ? ' novedad' : ' novedades');
            } else {
                countEl.textContent = '';
            }
        }
        if (itemsLeft === 0) {
            if (list) {
                list.innerHTML = EMPTY_NOTIF_HTML;
            }
            if (dot && dot.parentNode) {
                dot.parentNode.removeChild(dot);
            }
            if (foot) {
                foot.classList.add('is-hidden');
            }
        } else if (foot) {
            foot.classList.remove('is-hidden');
        }
    }

    function requestNotifications(url) {
        return fetch(url, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
                'X-CSRFToken': csrfToken()
            }
        }).then(function (response) {
            if (!response.ok) {
                throw new Error('HTTP ' + response.status);
            }
            return response.json();
        });
    }

    document.addEventListener('click', function (event) {
        var deleteBtn = event.target.closest ? event.target.closest('[data-notif-delete]') : null;
        if (deleteBtn) {
            event.preventDefault();
            event.stopPropagation();
            var logId = deleteBtn.getAttribute('data-notif-delete');
            var item = deleteBtn.closest('.notif-item');
            if (!item || deleteBtn.disabled) {
                return;
            }
            deleteBtn.disabled = true;
            requestNotifications('/admin-notificaciones/eliminar/' + encodeURIComponent(logId) + '/')
                .then(function (data) {
                    if (data && data.status === 'success') {
                        item.classList.add('is-removing');
                        window.setTimeout(function () {
                            if (item.parentNode) {
                                item.parentNode.removeChild(item);
                            }
                            updateNotifUI(data.remaining);
                        }, 240);
                    } else {
                        throw new Error('Respuesta inesperada');
                    }
                })
                .catch(function () {
                    deleteBtn.disabled = false;
                    mlToast('No se pudo eliminar la notificación. Inténtalo de nuevo.', 'danger');
                });
            return;
        }

        var clearBtn = event.target.closest ? event.target.closest('[data-notif-clear]') : null;
        if (clearBtn) {
            event.preventDefault();
            event.stopPropagation();
            if (clearBtn.disabled) {
                return;
            }
            clearBtn.disabled = true;
            requestNotifications('/admin-notificaciones/eliminar-todas/')
                .then(function (data) {
                    if (data && data.status === 'success') {
                        var items = $$('.notif-item', $('[data-notif-list]'));
                        items.forEach(function (item, index) {
                            item.style.transitionDelay = (index * 35) + 'ms';
                            item.classList.add('is-removing');
                        });
                        window.setTimeout(function () {
                            if (items.length) {
                                var list = $('[data-notif-list]');
                                if (list) {
                                    list.innerHTML = EMPTY_NOTIF_HTML;
                                }
                            }
                            updateNotifUI(0);
                        }, items.length * 35 + 260);
                    } else {
                        throw new Error('Respuesta inesperada');
                    }
                })
                .catch(function () {
                    clearBtn.disabled = false;
                    mlToast('No se pudieron eliminar las notificaciones. Inténtalo de nuevo.', 'danger');
                });
        }
    });

    /* ---------- Auto-envío de filtros en escritorio ---------- */
    $$('[data-autosubmit]').forEach(function (field) {
        field.addEventListener('change', function () {
            if (!FORMS_QUERY.matches) {
                return;
            }
            var form = field.form;
            if (form) {
                if (typeof form.requestSubmit === 'function') {
                    form.requestSubmit();
                } else {
                    form.submit();
                }
            }
        });
    });

    /* ---------- Slug automático ---------- */
    function slugify(value) {
        return String(value || '')
            .toLowerCase()
            .normalize('NFD')
            .replace(/[\u0300-\u036f]/g, '')
            .replace(/[^a-z0-9\s-]/g, '')
            .trim()
            .replace(/\s+/g, '-')
            .replace(/-+/g, '-');
    }

    $$('[data-slug-target]').forEach(function (target) {
        var scope = target.closest('form') || document;
        var source = $('[data-slug-source]', scope);
        if (!source) {
            return;
        }
        source.addEventListener('input', function () {
            target.value = slugify(source.value);
        });
    });

    /* ---------- Vista previa de imágenes ---------- */
    $$('[data-preview-input]').forEach(function (input) {
        input.addEventListener('change', function () {
            var boxSelector = input.getAttribute('data-preview-box');
            var box = boxSelector ? $(boxSelector) : null;
            if (!box) {
                return;
            }
            var file = input.files && input.files[0];
            if (!file || !file.type || file.type.indexOf('image/') !== 0) {
                return;
            }
            var img = $('[data-preview-img]', box);
            if (!img) {
                img = document.createElement('img');
                img.setAttribute('data-preview-img', '');
                img.alt = 'Vista previa de la imagen';
                box.appendChild(img);
            }
            var placeholder = $('[data-preview-placeholder]', box);
            if (placeholder) {
                placeholder.remove();
            }
            img.hidden = false;
            img.src = URL.createObjectURL(file);
        });
    });

    /* ---------- Categoría → Subcategorías ---------- */
    $$('[data-subcategories-url]').forEach(function (select) {
        var targetId = select.getAttribute('data-subcategories-target');
        var target = targetId ? document.getElementById(targetId) : null;
        if (!target) {
            var scope = select.closest('form') || document;
            target = $('select[name="product_type"]', scope);
        }
        if (!target) {
            return;
        }
        var basePlaceholder = target.getAttribute('data-placeholder') || 'Selecciona una subcategoría (opcional)';

        select.addEventListener('change', function () {
            var categoryId = select.value;
            var previous = target.value;

            if (!categoryId) {
                target.innerHTML = '';
                var emptyOpt = document.createElement('option');
                emptyOpt.value = '';
                emptyOpt.textContent = basePlaceholder;
                target.appendChild(emptyOpt);
                return;
            }

            target.disabled = true;
            target.innerHTML = '';
            var loading = document.createElement('option');
            loading.value = '';
            loading.textContent = 'Cargando subcategorías…';
            target.appendChild(loading);

            fetch(select.getAttribute('data-subcategories-url') + '?category_id=' + encodeURIComponent(categoryId), {
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            })
                .then(function (response) {
                    if (!response.ok) {
                        throw new Error('HTTP ' + response.status);
                    }
                    return response.json();
                })
                .then(function (items) {
                    target.innerHTML = '';
                    var first = document.createElement('option');
                    first.value = '';
                    first.textContent = basePlaceholder;
                    target.appendChild(first);
                    (items || []).forEach(function (item) {
                        var option = document.createElement('option');
                        option.value = item.id;
                        option.textContent = item.name;
                        if (String(item.id) === String(previous)) {
                            option.selected = true;
                        }
                        target.appendChild(option);
                    });
                })
                .catch(function () {
                    target.innerHTML = '';
                    var fallback = document.createElement('option');
                    fallback.value = '';
                    fallback.textContent = 'No se pudieron cargar las subcategorías';
                    target.appendChild(fallback);
                    mlToast('No se pudieron cargar las subcategorías. Revisa tu conexión.', 'danger');
                })
                .then(function () {
                    target.disabled = false;
                });
        });
    });

    /* ---------- Mostrar / ocultar contraseña (login y formularios) ---------- */
    $$('[data-peek]').forEach(function (btn) {
        btn.addEventListener('click', function () {
            var targetId = btn.getAttribute('data-peek');
            var input = targetId ? document.getElementById(targetId) : null;
            if (!input) {
                return;
            }
            var show = input.type === 'password';
            input.type = show ? 'text' : 'password';
            var icon = $('i', btn);
            if (icon) {
                icon.classList.toggle('bi-eye', !show);
                icon.classList.toggle('bi-eye-slash', show);
            }
            btn.setAttribute('aria-label', show ? 'Ocultar contraseña' : 'Mostrar contraseña');
            btn.setAttribute('aria-pressed', show ? 'true' : 'false');
        });
    });
})();
