/* ime_guard.js — 全局输入法（IME）守卫
   kay 11-25：中文输入法拼音未上屏就触发搜索；选词回车误触回车搜索。
   覆盖两条注册路径：oninput 属性（静态页面+动态插入，MutationObserver 包装）
   与 addEventListener('input')（原型劫持包装）。
   策略：合成（composing）期间屏蔽 input 即时回调；compositionend 后由浏览器
   final input 正常触发（Chrome/Firefox 规范时序）；Safari 系 input 先于
   compositionend，80ms 内无新 input 时兜底补发一次；合成选词回车全局拦截，
   不影响非合成态回车搜索与合成中方向键选词。 */
(function () {
    'use strict';
    /* 1) addEventListener('input') 包装：合成中不触发 */
    try {
        var proto = EventTarget.prototype;
        var origAEL = proto.addEventListener;
        proto.addEventListener = function (type, fn, opts) {
            if (type === 'input' && typeof fn === 'function' && !fn._imeWrapped) {
                var orig = fn;
                var wrapped = function (ev) {
                    if (this._imeComposing) return;
                    return orig.call(this, ev);
                };
                wrapped._imeWrapped = true;
                fn = wrapped;
            }
            return origAEL.call(this, type, fn, opts);
        };
    } catch (err) { /* 原型劫持失败时仍保留属性包装路径 */ }

    /* 2) oninput 属性包装（含动态插入节点） */
    function guardAttr(el) {
        if (!el || el.nodeType !== 1 || el._imeGuarded) return;
        if (!el.hasAttribute || !el.hasAttribute('oninput')) return;
        var raw = el.getAttribute('oninput') || '';
        el._imeGuarded = true;
        if (raw.indexOf('_imeComposing') !== -1) return;
        el.setAttribute('oninput', 'if(this._imeComposing)return;' + raw);
    }
    function scanNode(n) {
        if (!n || n.nodeType !== 1) return;
        guardAttr(n);
        if (n.querySelectorAll) {
            var list = n.querySelectorAll('[oninput]');
            for (var i = 0; i < list.length; i++) guardAttr(list[i]);
        }
    }
    document.addEventListener('DOMContentLoaded', function () { scanNode(document.documentElement); });
    if (window.MutationObserver) {
        new MutationObserver(function (muts) {
            for (var i = 0; i < muts.length; i++) {
                var ns = muts[i].addedNodes;
                for (var j = 0; j < ns.length; j++) scanNode(ns[j]);
            }
        }).observe(document.documentElement, { childList: true, subtree: true });
    }

    /* 3) 合成状态标记 */
    document.addEventListener('compositionstart', function (e) {
        if (e.target && e.target.nodeType === 1) {
            e.target._imeComposing = true;
            e.target._imeInputTs = Date.now();
        }
    }, true);
    document.addEventListener('input', function (e) {
        if (e.target && e.target.nodeType === 1) e.target._imeInputTs = Date.now();
    }, true);
    document.addEventListener('compositionend', function (e) {
        var t = e.target;
        if (!t || t.nodeType !== 1 || !t._imeComposing) return;
        t._imeComposing = false;
        var base = t._imeInputTs || 0;
        setTimeout(function () {
            if (!t.isConnected) return;
            if ((t._imeInputTs || 0) <= base) {
                try { t.dispatchEvent(new Event('input', { bubbles: true })); } catch (err) {}
            }
        }, 80);
    }, true);

    /* 4) 合成中回车=选词确认，拦截以防误触回车搜索；非合成回车不受影响 */
    document.addEventListener('keydown', function (e) {
        var t = e.target;
        if (!t || t.nodeType !== 1) return;
        if (e.key !== 'Enter' || !(e.isComposing || e.keyCode === 229)) return;
        var tag = t.tagName;
        if (tag === 'INPUT' || tag === 'TEXTAREA' || t.isContentEditable) {
            e.stopImmediatePropagation();
        }
    }, true);
})();
