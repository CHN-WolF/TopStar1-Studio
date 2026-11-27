/* TopStar1 Studio — PyWebView Frontend Controller (Vanilla JS, Zero Build) */
(function () {
  "use strict";

  // ---- Complete Bilingual Dictionary (ZH / EN) ----
  const I18N = {
    zh: {
      app_title: "TopStar1 Studio",
      app_subtitle: "歌曲转换工具",
      studio_title: "TopStar1 Studio",
      studio_sub: "封面高清微调与实时预览",
      studio_back: "返回主界面",
      t1_dir_label: "1代游戏目录",
      t2_dir_label: "2代游戏目录",
      t1_dir_placeholder: "请选择 1代游戏根目录（含 Pack / Addsong）",
      t2_dir_placeholder: "请选择 2代游戏根目录（含 Music）",
      choose_dir: "选择目录...",
      t1_unrecognized: "未识别到 Pack 或 Addsong（请重新选择 1代目录）",
      t2_unrecognized: "未识别到 Music 目录（请重新选择 2代目录）",
      t2_output_prefix: "目标输出：",
      pack_label: "官方Pack",
      addsong_label: "Addsong",
      search_placeholder: "搜索 ID / 歌名 / 歌手...",
      sel_missing: "仅选未转换",
      sel_existing: "仅选已存在",
      sel_all: "全选",
      sel_none: "取消全选",
      refresh: "刷新列表",
      checked_count: (n) => `已勾选 <strong>${n}</strong> 首`,
      col_sid: "歌曲 ID",
      col_title: "歌名",
      col_singer: "歌手",
      col_source: "来源",
      col_status: "状态",
      src_pack: "官方Pack",
      src_addsong: "Addsong",
      status_missing: "未转换",
      status_exist: "2代已存在",
      empty_list: "暂无歌曲数据，请先选择有效的 1代 游戏目录",
      act_convert: "转换选中到 2代 Music",
      act_rebuild: "仅重生成选中歌曲封面",
      act_export: "导出为 1代标准单曲",
      act_studio: "封面微调预览...",
      act_stop: "停止任务",
      act_stopping: "正在停止...",
      stopping_status: "正在中止任务，等待当前歌曲处理完成...",
      done_cancelled: (done, total) => `任务已中止（已完成 ${done}/${total} 首）`,
      show_log: "显示详细日志",
      opt_online_hd: "联网获取高清封面（优先官方专辑图）",
      opt_upscale_4x: (eng) => `无高清时自动 4倍超清放大（${eng}）`,
      btn_platforms_main: (a, t) => `搜索平台筛选 (${a}/${t})...`,
      btn_platforms_studio: (a, t) => `平台 (${a}/${t})`,
      scan_summary: (tot, miss, ex) => `共扫描到 ${tot} 首（未转换 ${miss}，2代已存在 ${ex}）`,
      select_dirs_hint: "请选择 1代 和 2代 游戏目录",
      log_title: "运行日志",
      log_copy: "复制",
      log_clear: "清空",
      log_copied: "日志已复制到剪贴板",
      // Studio
      st_prev: "上一首",
      st_next: "下一首",
      st_ambient: "边缘模糊填充",
      st_zoom2x: "2倍放大预览",
      st_hint: "左键拖拽调整位置 · 滚轮平滑缩放 · 双击滑块复位 · PageUp / PageDown 切歌 · 导出自动 4倍超采样渲染",
      st_title_lbl: "歌名",
      st_singer_lbl: "歌手",
      st_search: "搜高清封面",
      st_next_cand: "换一张",
      st_next_cand_n: (i, t) => `换一张 (${i}/${t})`,
      st_only_one: "仅1张",
      st_gallery: "全部候选",
      st_gallery_n: (t) => `全部候选 (${t})`,
      st_upscale: "4倍超清放大",
      st_restore: "恢复原底图",
      st_pick_local: "本地选图...",
      st_web_hint: "浏览器搜图（右键复制图片后按 Ctrl+V 直接粘贴）：",
      st_google: "谷歌图片搜索",
      st_baidu: "百度图片搜索",
      st_paste: "粘贴剪贴板 (Ctrl+V)",
      st_ox: "左右偏移 (X)",
      st_oy: "上下偏移 (Y)",
      st_zoom: "图片缩放",
      st_reset: "重置位置/缩放",
      st_save: "保存并写入 pak",
      st_searching: (n) => `正在 ${n} 个平台并发搜索并视觉去重...`,
      st_upscaling: (eng) => `正在执行 4倍超清放大（${eng}）...`,
      st_saving: "正在 4倍超采样渲染并写入 pak...",
      st_search_empty: "所选平台未搜到匹配的高清封面，可调整平台筛选或点“4倍超清放大”",
      st_opened_google: "已在浏览器打开谷歌图片，复制图片后回此处按 Ctrl+V 即可粘贴",
      st_opened_baidu: "已在浏览器打开百度图片，复制图片后回此处按 Ctrl+V 即可粘贴",
      st_clip_empty: "剪贴板中没有图片，请在浏览器图片上右键“复制图片”后再试",
      st_no_local: "未找到该歌曲对应的 1代原底图",
      // Modals
      plat_modal_title: "搜索平台筛选设置",
      plat_presets: "快捷预设：",
      preset_all: "全选",
      preset_music: "仅权威音乐平台",
      preset_kr: "韩语推荐",
      preset_cn: "华语推荐",
      preset_none: "全不选",
      plat_grp_music: "权威音乐平台",
      plat_grp_web: "搜索引擎",
      plat_count: (a, t) => `已启用 ${a} / ${t} 个平台`,
      plat_need_one: "请至少勾选 1 个搜索平台",
      plat_saved: (a, t) => `已保存搜索平台设置（${a}/${t}）`,
      gal_title: (sid, n) => `全部候选高清封面 — ${sid}（共 ${n} 张，点击任意图立即应用）`,
      gal_all: (n) => `全部 (${n})`,
      cancel: "取消",
      confirm: "确认",
      save_apply: "确定保存",
      // Task messages
      err_no_t2: "请先在第 1 步选择有效的 2代游戏目录（需包含 Music 文件夹）",
      err_no_sel: "请先勾选至少一首歌曲",
      err_no_exist_sel: "请勾选至少一首“2代已存在”的歌曲来重生成封面",
      err_no_pack_sel: "请勾选至少一首“官方Pack”歌曲来导出 1代标准单曲",
      err_no_t2_songs: "2代 Music 目录中未找到任何歌曲（需包含 preview_*.pak）",
      err_busy: "当前有任务正在执行，请等待完成",
      confirm_overwrite_title: "覆盖确认",
      confirm_overwrite_msg: (n, preview) => `选中有 ${n} 首在 2代 Music 中已存在（${preview}），是否覆盖？`,
      prog_convert: (i, t, sid) => `(${i}/${t}) 正在转换：${sid}`,
      prog_export: (i, t, sid) => `(${i}/${t}) 正在导出：${sid}`,
      prog_cover: (i, t, sid) => `(${i}/${t}) 正在重生成封面：${sid}`,
      done_ok: (mode, out) => {
        const lbl = mode === "cover" ? "歌曲封面" : mode === "export" ? "1代标准单曲" : "2代歌曲";
        return `所选${lbl}已全部处理完成！输出：${out}`;
      },
      done_partial: (n, list) => `处理完成，但有 ${n} 首失败：${list}`,
    },
    en: {
      app_title: "TopStar1 Studio",
      app_subtitle: "Song Converter",
      studio_title: "TopStar1 Studio",
      studio_sub: "HD Cover Studio",
      studio_back: "Back to Library",
      t1_dir_label: "TopStar 1 Dir",
      t2_dir_label: "TopStar 2 Dir",
      t1_dir_placeholder: "Select TopStar 1 root folder (with Pack / Addsong)",
      t2_dir_placeholder: "Select TopStar 2 root folder (with Music)",
      choose_dir: "Browse...",
      t1_unrecognized: "Pack / Addsong not found (select TopStar 1 folder)",
      t2_unrecognized: "Music folder not found (select TopStar 2 folder)",
      t2_output_prefix: "Output: ",
      pack_label: "Official Pack",
      addsong_label: "Addsong",
      search_placeholder: "Search ID / Title / Artist...",
      sel_missing: "Select Missing",
      sel_existing: "Select Existing",
      sel_all: "Select All",
      sel_none: "Clear All",
      refresh: "Refresh",
      checked_count: (n) => `Selected <strong>${n}</strong>`,
      col_sid: "Song ID",
      col_title: "Title",
      col_singer: "Artist",
      col_source: "Source",
      col_status: "Status",
      src_pack: "Official Pack",
      src_addsong: "Addsong",
      status_missing: "Unconverted",
      status_exist: "In TopStar 2",
      empty_list: "No songs scanned yet. Select a valid TopStar 1 directory above.",
      act_convert: "Convert to TopStar 2 Music",
      act_rebuild: "Rebuild Selected Covers",
      act_export: "Export TopStar 1 Songs",
      act_studio: "Cover Preview...",
      act_stop: "Stop",
      act_stopping: "Stopping...",
      stopping_status: "Stopping after current song finishes...",
      done_cancelled: (done, total) => `Task stopped (${done}/${total} completed)`,
      show_log: "Show Detailed Log",
      opt_online_hd: "Fetch Online HD Covers (Official Artwork First)",
      opt_upscale_4x: (eng) => `Auto 4x AI Upscale Fallback (${eng})`,
      btn_platforms_main: (a, t) => `Sources (${a}/${t})...`,
      btn_platforms_studio: (a, t) => `Sources (${a}/${t})`,
      scan_summary: (tot, miss, ex) => `Scanned ${tot} songs (${miss} unconverted, ${ex} in TopStar 2)`,
      select_dirs_hint: "Select TopStar 1 and TopStar 2 directories",
      log_title: "Activity Log",
      log_copy: "Copy",
      log_clear: "Clear",
      log_copied: "Log copied to clipboard",
      // Studio
      st_prev: "Prev",
      st_next: "Next",
      st_ambient: "Edge Blur Fill",
      st_zoom2x: "2x Preview",
      st_hint: "Drag to pan · Scroll to zoom · Double-click slider to reset · PageUp / PageDown to switch · 4x supersampled export",
      st_title_lbl: "Title",
      st_singer_lbl: "Artist",
      st_search: "Fetch HD Art",
      st_next_cand: "Next Art",
      st_next_cand_n: (i, t) => `Next (${i}/${t})`,
      st_only_one: "Only 1",
      st_gallery: "All Results",
      st_gallery_n: (t) => `Gallery (${t})`,
      st_upscale: "4x AI Upscale",
      st_restore: "Original Art",
      st_pick_local: "Local Image...",
      st_web_hint: "Browser image search (Right-click Copy Image → press Ctrl+V here):",
      st_google: "Google Images",
      st_baidu: "Baidu Images",
      st_paste: "Paste Image (Ctrl+V)",
      st_ox: "Offset X",
      st_oy: "Offset Y",
      st_zoom: "Zoom",
      st_reset: "Reset Position / Zoom",
      st_save: "Save & Write to PAK",
      st_searching: (n) => `Searching ${n} platforms & deduplicating visually...`,
      st_upscaling: (eng) => `Running 4x upscale (${eng})...`,
      st_saving: "Rendering 4x supersampled cover & writing PAK...",
      st_search_empty: "No matching HD artwork found on selected platforms. Try more sources or 4x Upscale.",
      st_opened_google: "Opened Google Images in browser — Copy any image and press Ctrl+V here",
      st_opened_baidu: "Opened Baidu Images in browser — Copy any image and press Ctrl+V here",
      st_clip_empty: "No image in clipboard. Right-click an image in browser and choose Copy Image first.",
      st_no_local: "Original TopStar 1 eyecatch not found for this song",
      // Modals
      plat_modal_title: "Artwork Search Platforms",
      plat_presets: "Presets:",
      preset_all: "Select All",
      preset_music: "Music Platforms Only",
      preset_kr: "K-Pop Focus",
      preset_cn: "C-Pop Focus",
      preset_none: "Clear All",
      plat_grp_music: "Authoritative Music Platforms",
      plat_grp_web: "Web Image Search Engines",
      plat_count: (a, t) => `${a} / ${t} platforms enabled`,
      plat_need_one: "Please select at least 1 platform",
      plat_saved: (a, t) => `Saved search platforms (${a}/${t})`,
      gal_title: (sid, n) => `All HD Cover Candidates — ${sid} (${n} unique, click to apply)`,
      gal_all: (n) => `All (${n})`,
      cancel: "Cancel",
      confirm: "Confirm",
      save_apply: "Save",
      // Task messages
      err_no_t2: "Select a valid TopStar 2 directory (containing Music) first",
      err_no_sel: "Please check at least one song first",
      err_no_exist_sel: "Please check at least one song already in TopStar 2",
      err_no_pack_sel: "Please check at least one Official Pack song to export",
      err_no_t2_songs: "No TopStar 2 songs found (missing preview_*.pak)",
      err_busy: "A task is currently running. Please wait.",
      confirm_overwrite_title: "Confirm Overwrite",
      confirm_overwrite_msg: (n, preview) => `${n} selected song(s) already exist in TopStar 2 Music (${preview}). Overwrite?`,
      prog_convert: (i, t, sid) => `(${i}/${t}) Converting: ${sid}`,
      prog_export: (i, t, sid) => `(${i}/${t}) Exporting: ${sid}`,
      prog_cover: (i, t, sid) => `(${i}/${t}) Rebuilding cover: ${sid}`,
      done_ok: (mode, out) => {
        const lbl = mode === "cover" ? "covers" : mode === "export" ? "TopStar 1 exports" : "TopStar 2 songs";
        return `All selected ${lbl} completed! Output: ${out}`;
      },
      done_partial: (n, list) => `Completed with ${n} failure(s): ${list}`,
    },
  };

  // ---- App State ----
  const state = {
    lang: "zh",
    theme: "light",
    busy: false,
    upscaleEngine: "4x",
    platforms: [],
    enabledPlatforms: new Set(),
    scan: { t1_root: "", t2_root: "", pack_name: "", addsong_name: "", t2_music: "", songs: [], total: 0, missing: 0, existing: 0 },
    checkedKeys: new Set(),
    focusedKey: null,
    searchQuery: "",
    // Cover Studio state
    studioOpen: false,
    studioSongs: [],
    studioIndex: 0,
    studioSid: "",
    studioOx: 0,
    studioOy: 0,
    studioZoom: 1.0,
    studioRecZoom: 1.0,
    studioHasEye: false,
    studioHasLocal: false,
    studioStatusZh: "",
    studioStatusEn: "",
    studioStatusKind: "ok",
    studioCandidates: [],
    studioCandIdx: -1,
    renderSeq: 0,
    lastAppliedSeq: 0,
  };

  const $ = (id) => document.getElementById(id);
  const tr = (key, ...args) => {
    const dict = I18N[state.lang] || I18N.zh;
    const val = dict[key];
    return typeof val === "function" ? val(...args) : (val ?? key);
  };

  const api = () => window.pywebview && window.pywebview.api;

  // ---- Toast & Confirm ----
  function showToast(message, kind = "ok", duration = 3200) {
    const stack = $("toast-stack");
    const el = document.createElement("div");
    el.className = `toast ${kind}`;
    el.textContent = message;
    stack.appendChild(el);
    setTimeout(() => {
      el.style.opacity = "0";
      el.style.transform = "translateY(6px)";
      el.style.transition = "all 0.2s ease";
      setTimeout(() => el.remove(), 220);
    }, duration);
  }

  let confirmResolve = null;
  function showConfirm(title, message) {
    return new Promise((resolve) => {
      confirmResolve = resolve;
      $("cfm-title").textContent = title;
      $("cfm-msg").textContent = message;
      $("modal-confirm").classList.add("open");
    });
  }
  $("cfm-cancel").addEventListener("click", () => {
    $("modal-confirm").classList.remove("open");
    if (confirmResolve) confirmResolve(false);
    confirmResolve = null;
  });
  $("cfm-ok").addEventListener("click", () => {
    $("modal-confirm").classList.remove("open");
    if (confirmResolve) confirmResolve(true);
    confirmResolve = null;
  });

  // ---- Theme & Language Hot-Switching ----
  function applyTheme(theme, persist = false) {
    state.theme = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", state.theme);
    $("theme-light").classList.toggle("active", state.theme === "light");
    $("theme-dark").classList.toggle("active", state.theme === "dark");
    if (persist && api()) api().save_prefs({ theme: state.theme });
  }

  function applyLang(lang, persist = false) {
    state.lang = lang === "en" ? "en" : "zh";
    document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
    document.title = tr("app_title");
    $("lang-zh").classList.toggle("active", state.lang === "zh");
    $("lang-en").classList.toggle("active", state.lang === "en");

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const k = el.getAttribute("data-i18n");
      const val = I18N[state.lang][k];
      if (typeof val === "string") el.textContent = val;
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const k = el.getAttribute("data-i18n-placeholder");
      const val = I18N[state.lang][k];
      if (typeof val === "string") el.placeholder = val;
    });

    updateTitlebarMode();
    $("lbl-upscale-4x").textContent = tr("opt_upscale_4x", state.upscaleEngine);
    refreshPlatformButtons();
    renderDirInfo();
    renderSongTable();
    renderSummaryStatus();
    refreshStudioLabels();
    if (persist && api()) api().save_prefs({ lang: state.lang });
  }

  function updateTitlebarMode() {
    if (state.studioOpen) {
      $("btn-studio-back").style.display = "inline-flex";
      $("brand-icon").style.display = "none";
      $("titlebar-title").textContent = tr("studio_title");
      $("titlebar-sub").textContent = tr("studio_sub");
    } else {
      $("btn-studio-back").style.display = "none";
      $("brand-icon").style.display = "inline-flex";
      $("titlebar-title").textContent = tr("app_title");
      $("titlebar-sub").textContent = tr("app_subtitle");
    }
  }

  function setToggleVisual(wrapId, inputId, checked) {
    $(inputId).checked = !!checked;
    $(wrapId).classList.toggle("on", !!checked);
  }

  function refreshPlatformButtons() {
    const a = state.enabledPlatforms.size;
    const t = state.platforms.length || 15;
    $("btn-platforms-main").textContent = tr("btn_platforms_main", a, t);
    $("st-btn-platforms").textContent = tr("btn_platforms_studio", a, t);
  }

  // ---- Main View Rendering ----
  function renderDirInfo() {
    const s = state.scan;
    $("input-t1").value = s.t1_root || "";
    $("input-t2").value = s.t2_root || "";

    const p1 = [];
    if (s.pack_name) p1.push(`${tr("pack_label")}: ${s.pack_name}`);
    if (s.addsong_name) p1.push(`${tr("addsong_label")}: ${s.addsong_name}`);
    $("info-t1").textContent = p1.length ? p1.join("  ·  ") : tr("t1_unrecognized");
    $("info-t2").textContent = s.t2_music ? `${tr("t2_output_prefix")}${s.t2_music}` : tr("t2_unrecognized");
  }

  function visibleSongs() {
    const kw = state.searchQuery.trim().toLowerCase();
    const list = state.scan.songs || [];
    if (!kw) return list;
    return list.filter(
      (r) =>
        r.sid.toLowerCase().includes(kw) ||
        (r.title || "").toLowerCase().includes(kw) ||
        (r.singer || "").toLowerCase().includes(kw)
    );
  }

  function renderSongTable() {
    const rows = visibleSongs();
    const tbody = $("song-tbody");
    $("empty-state").style.display = rows.length ? "none" : "block";

    const frag = document.createDocumentFragment();
    for (const r of rows) {
      const trEl = document.createElement("tr");
      const isChecked = state.checkedKeys.has(r.key);
      if (isChecked) trEl.classList.add("checked");
      if (state.focusedKey === r.key) trEl.classList.add("focused");
      trEl.dataset.key = r.key;

      const srcText = r.source === "pack" ? tr("src_pack") : tr("src_addsong");
      const stText = r.exists ? tr("status_exist") : tr("status_missing");
      const stCls = r.exists ? "pill-exist" : "pill-missing";

      trEl.innerHTML = `
        <td class="col-check">
          <span class="chk ${isChecked ? "checked" : ""}">
            <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="2 6.5 4.8 9.2 10 3"/></svg>
          </span>
        </td>
        <td class="sid-cell" title="${escHtml(r.sid)}">${escHtml(r.sid)}</td>
        <td class="title-cell" title="${escHtml(r.title)}">${escHtml(r.title)}</td>
        <td class="singer-cell" title="${escHtml(r.singer)}">${escHtml(r.singer || "—")}</td>
        <td class="col-source"><span class="pill pill-src">${escHtml(srcText)}</span></td>
        <td class="col-status"><span class="pill ${stCls}">${escHtml(stText)}</span></td>
      `;

      trEl.addEventListener("click", () => {
        state.focusedKey = r.key;
        if (state.checkedKeys.has(r.key)) state.checkedKeys.delete(r.key);
        else state.checkedKeys.add(r.key);
        renderSongTable();
      });
      trEl.addEventListener("dblclick", () => {
        if (r.exists) openStudio(r.sid);
      });
      frag.appendChild(trEl);
    }
    tbody.innerHTML = "";
    tbody.appendChild(frag);

    const allVisChecked = rows.length > 0 && rows.every((r) => state.checkedKeys.has(r.key));
    $("hdr-check").classList.toggle("checked", allVisChecked);
    $("sel-count-pill").innerHTML = tr("checked_count", state.checkedKeys.size);
  }

  function renderSummaryStatus() {
    if (state.busy) return;
    const s = state.scan;
    $("status-text").textContent = s.total > 0 ? tr("scan_summary", s.total, s.missing, s.existing) : tr("select_dirs_hint");
    $("progress-pct").textContent = "";
  }

  function setMainBusy(busy) {
    state.busy = !!busy;
    ["btn-convert", "btn-rebuild", "btn-export", "btn-open-studio", "btn-pick-t1", "btn-pick-t2", "btn-refresh", "btn-platforms-main"].forEach((id) => {
      $(id).disabled = state.busy;
    });
    const stopBtn = $("btn-stop-task");
    if (stopBtn) {
      stopBtn.style.display = state.busy ? "inline-flex" : "none";
      stopBtn.disabled = false;
      $("btn-stop-label").textContent = tr("act_stop");
    }
  }

  function appendLog(text, level = "info") {
    const body = $("log-body");
    const line = document.createElement("div");
    line.className = `log-line ${level}`;
    line.textContent = text;
    body.appendChild(line);
    body.scrollTop = body.scrollHeight;
  }

  function escHtml(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // ---- Cover Studio Logic ----
  function updateSliderStyle(sliderEl) {
    const min = parseFloat(sliderEl.min);
    const max = parseFloat(sliderEl.max);
    const val = parseFloat(sliderEl.value);
    const pct = ((val - min) / (max - min)) * 100;
    sliderEl.style.setProperty("--pct", `${Math.max(0, Math.min(100, pct))}%`);
  }

  function syncSlidersFromState() {
    $("st-sl-ox").value = Math.round(state.studioOx);
    $("st-sl-oy").value = Math.round(state.studioOy);
    $("st-sl-zoom").value = state.studioZoom.toFixed(2);
    $("st-val-ox").textContent = `${Math.round(state.studioOx)}`;
    $("st-val-oy").textContent = `${Math.round(state.studioOy)}`;
    $("st-val-zoom").textContent = `${state.studioZoom.toFixed(2)}×`;
    updateSliderStyle($("st-sl-ox"));
    updateSliderStyle($("st-sl-oy"));
    updateSliderStyle($("st-sl-zoom"));
  }

  function refreshStudioLabels() {
    if (!state.studioOpen) return;
    $("st-status-text").textContent = state.lang === "en" ? state.studioStatusEn : state.studioStatusZh;
    const total = state.studioCandidates.length;
    if (total > 1) {
      $("st-btn-next-cand").textContent = tr("st_next_cand_n", state.studioCandIdx + 1, total);
      $("st-btn-next-cand").disabled = false;
    } else if (total === 1) {
      $("st-btn-next-cand").textContent = tr("st_only_one");
      $("st-btn-next-cand").disabled = true;
    } else {
      $("st-btn-next-cand").textContent = tr("st_next_cand");
      $("st-btn-next-cand").disabled = true;
    }
    if (total > 0) {
      $("st-btn-gallery").textContent = tr("st_gallery_n", total);
      $("st-btn-gallery").disabled = false;
    } else {
      $("st-btn-gallery").textContent = tr("st_gallery");
      $("st-btn-gallery").disabled = true;
    }
  }

  function setStudioStatus(zh, en, kind = "ok") {
    state.studioStatusZh = zh;
    state.studioStatusEn = en;
    state.studioStatusKind = kind;
    const dot = $("st-dot");
    dot.className = `status-dot ${kind === "busy" ? "busy" : kind === "muted" ? "muted" : ""}`;
    $("st-status-text").textContent = state.lang === "en" ? en : zh;
  }

  function setStudioLoading(visible, text = "") {
    $("st-loading").classList.toggle("visible", !!visible);
    if (text) $("st-loading-text").textContent = text;
    ["st-btn-search", "st-btn-platforms", "st-btn-upscale", "st-btn-restore", "st-btn-pick", "st-btn-save"].forEach((id) => {
      $(id).disabled = !!visible;
    });
    if (visible) {
      $("st-btn-next-cand").disabled = true;
      $("st-btn-gallery").disabled = true;
    } else {
      refreshStudioLabels();
    }
  }

  function applyStudioSongState(st) {
    if (!st || !st.ok) return;
    state.studioIndex = st.index;
    state.studioSid = st.sid;
    state.studioOx = st.offset_x || 0;
    state.studioOy = st.offset_y || 0;
    state.studioZoom = st.zoom || 1.0;
    state.studioRecZoom = st.recommended_zoom || 1.0;
    state.studioHasEye = !!st.has_eyecatch;
    state.studioHasLocal = !!st.has_local;
    state.studioCandidates = [];
    state.studioCandIdx = -1;

    $("st-song-select").value = String(st.index);
    $("st-counter").textContent = `${st.index + 1} / ${st.total}`;
    $("st-title").value = st.title || "";
    $("st-singer").value = st.singer || "";
    if (st.preview) $("st-preview-img").src = st.preview;

    syncSlidersFromState();
    setStudioStatus(st.status_zh || "", st.status_en || "", st.source_kind === "fallback" ? "muted" : "ok");
    refreshStudioLabels();
  }

  async function openStudio(initialSid = null, customTarget = null) {
    if (!api()) return;
    const res = await api().studio_open(
      initialSid,
      customTarget,
      $("st-chk-ambient").checked,
      $("st-chk-zoom2x").checked ? 2 : 1
    );
    if (!res || !res.ok) {
      showToast(res && res.code === "no_t2_songs" ? tr("err_no_t2_songs") : tr("err_no_t2"), "warn");
      return;
    }
    state.studioSongs = res.songs || [];
    const sel = $("st-song-select");
    sel.innerHTML = "";
    state.studioSongs.forEach((s, idx) => {
      const opt = document.createElement("option");
      opt.value = String(idx);
      opt.textContent = s.sid;
      sel.appendChild(opt);
    });

    state.studioOpen = true;
    $("studio-overlay").classList.add("open");
    $("studio-overlay").setAttribute("aria-hidden", "false");
    syncPreviewZoomClass();
    updateTitlebarMode();
    applyStudioSongState(res.state);
  }

  function closeStudio() {
    state.studioOpen = false;
    $("studio-overlay").classList.remove("open");
    $("studio-overlay").setAttribute("aria-hidden", "true");
    updateTitlebarMode();
  }

  function syncPreviewZoomClass() {
    const imgEl = $("st-preview-img");
    const is2x = $("st-chk-zoom2x").checked;
    imgEl.classList.toggle("zoom-2x", is2x);
    imgEl.classList.toggle("zoom-1x", !is2x);
  }

  async function studioLoadByIndex(idx) {
    if (!api() || !state.studioSongs.length) return;
    const target = ((idx % state.studioSongs.length) + state.studioSongs.length) % state.studioSongs.length;
    setStudioStatus(state.studioSongs[target].sid + " ...", state.studioSongs[target].sid + " ...", "busy");
    const st = await api().studio_load_song(
      target,
      $("st-chk-ambient").checked,
      $("st-chk-zoom2x").checked ? 2 : 1
    );
    syncPreviewZoomClass();
    applyStudioSongState(st);
  }

  let renderTimer = null;
  let settleTimer = null;
  function requestStudioRender(fast = true) {
    if (!api() || !state.studioOpen || !state.studioHasEye) return;
    const doCall = async (isFast) => {
      const seq = ++state.renderSeq;
      const res = await api().studio_render(
        $("st-title").value,
        $("st-singer").value,
        state.studioOx,
        state.studioOy,
        state.studioZoom,
        $("st-chk-ambient").checked,
        $("st-chk-zoom2x").checked ? 2 : 1,
        isFast,
        seq
      );
      if (res && res.ok && res.preview && res.seq >= state.lastAppliedSeq) {
        state.lastAppliedSeq = res.seq;
        $("st-preview-img").src = res.preview;
      }
    };

    if (!fast) {
      clearTimeout(renderTimer);
      clearTimeout(settleTimer);
      renderTimer = null;
      doCall(false);
      return;
    }

    if (!renderTimer) {
      renderTimer = setTimeout(() => {
        renderTimer = null;
        doCall(true);
      }, 24);
    }
    clearTimeout(settleTimer);
    settleTimer = setTimeout(() => doCall(false), 180);
  }

  let hudTimer = null;
  function showHud() {
    const hud = $("st-hud");
    const sx = Math.round(state.studioOx);
    const sy = Math.round(state.studioOy);
    hud.textContent = `X ${sx >= 0 ? "+" : ""}${sx}  ·  Y ${sy >= 0 ? "+" : ""}${sy}  ·  ${state.studioZoom.toFixed(2)}×`;
    hud.classList.add("visible");
    clearTimeout(hudTimer);
    hudTimer = setTimeout(() => hud.classList.remove("visible"), 1100);
  }

  // ---- Platform Filter Modal ----
  let draftPlatforms = new Set();
  function openPlatformModal() {
    draftPlatforms = new Set(state.enabledPlatforms);
    renderPlatformModalGrid();
    $("modal-platforms").classList.add("open");
  }

  function renderPlatformModalGrid() {
    const musicGrid = $("plat-grid-music");
    const webGrid = $("plat-grid-web");
    musicGrid.innerHTML = "";
    webGrid.innerHTML = "";

    for (const p of state.platforms) {
      const item = document.createElement("div");
      const checked = draftPlatforms.has(p.id);
      item.className = `plat-item ${checked ? "checked" : ""}`;
      item.innerHTML = `
        <span class="chk ${checked ? "checked" : ""}">
          <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="2 6.5 4.8 9.2 10 3"/></svg>
        </span>
        <span>${escHtml(p.label)}</span>
      `;
      item.addEventListener("click", () => {
        if (draftPlatforms.has(p.id)) draftPlatforms.delete(p.id);
        else draftPlatforms.add(p.id);
        renderPlatformModalGrid();
      });
      if (p.category === "搜索引擎") webGrid.appendChild(item);
      else musicGrid.appendChild(item);
    }
    $("plat-count-lbl").textContent = tr("plat_count", draftPlatforms.size, state.platforms.length);
  }

  document.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = btn.getAttribute("data-preset");
      if (p === "all") draftPlatforms = new Set(state.platforms.map((x) => x.id));
      else if (p === "none") draftPlatforms = new Set();
      else if (p === "music") draftPlatforms = new Set(state.platforms.filter((x) => x.category !== "搜索引擎").map((x) => x.id));
      else if (p === "kr") draftPlatforms = new Set(["itunes", "ytmusic", "vibe", "melon", "genie", "youtube", "deezer", "qq", "netease"]);
      else if (p === "cn") draftPlatforms = new Set(["itunes", "ytmusic", "qq", "netease", "kugou", "kuwo", "bing", "so360"]);
      renderPlatformModalGrid();
    });
  });

  $("plat-close").addEventListener("click", () => $("modal-platforms").classList.remove("open"));
  $("plat-cancel").addEventListener("click", () => $("modal-platforms").classList.remove("open"));
  $("plat-save").addEventListener("click", async () => {
    if (draftPlatforms.size === 0) {
      showToast(tr("plat_need_one"), "warn");
      return;
    }
    state.enabledPlatforms = new Set(draftPlatforms);
    refreshPlatformButtons();
    $("modal-platforms").classList.remove("open");
    if (api()) await api().save_prefs({ enabled_platforms: Array.from(state.enabledPlatforms) });
    showToast(tr("plat_saved", state.enabledPlatforms.size, state.platforms.length), "ok");
  });

  // ---- Candidate Gallery Modal ----
  let galleryFilterPid = "all";
  function openGalleryModal() {
    if (!state.studioCandidates.length) return;
    galleryFilterPid = "all";
    $("gal-title").textContent = tr("gal_title", state.studioSid, state.studioCandidates.length);
    renderGalleryTabs();
    renderGalleryGrid();
    $("modal-gallery").classList.add("open");
  }

  function renderGalleryTabs() {
    const counts = {};
    for (const c of state.studioCandidates) {
      const pid = c.platform || "other";
      counts[pid] = (counts[pid] || 0) + 1;
    }
    const tabs = $("gal-tabs");
    tabs.innerHTML = "";
    const makeTab = (pid, label) => {
      const b = document.createElement("button");
      b.className = `gallery-tab ${galleryFilterPid === pid ? "active" : ""}`;
      b.textContent = label;
      b.addEventListener("click", () => {
        galleryFilterPid = pid;
        renderGalleryTabs();
        renderGalleryGrid();
      });
      tabs.appendChild(b);
    };
    makeTab("all", tr("gal_all", state.studioCandidates.length));
    for (const p of state.platforms) {
      if (counts[p.id]) {
        const shortName = p.label.split(" (")[0].replace("Apple Music / ", "");
        makeTab(p.id, `${shortName} (${counts[p.id]})`);
      }
    }
  }

  function renderGalleryGrid() {
    const grid = $("gal-grid");
    grid.innerHTML = "";
    const filtered = state.studioCandidates.filter(
      (c) => galleryFilterPid === "all" || (c.platform || "other") === galleryFilterPid
    );
    const frag = document.createDocumentFragment();
    for (const c of filtered) {
      const card = document.createElement("div");
      card.className = `gal-card ${c.index === state.studioCandIdx ? "current" : ""}`;
      const tag = c.tier_label ? `[${c.tier_label}] ` : "";
      card.innerHTML = `
        <div class="gal-thumb-box">${c.thumb ? `<img src="${c.thumb}" loading="lazy" />` : ""}</div>
        <div class="gal-meta" title="${escHtml(tag + c.source)}">#${c.index + 1} ${escHtml(tag + c.source)}</div>
        <div class="gal-sub tabular" title="${escHtml(c.album)}">${escHtml(c.size)} · ${escHtml(c.album)}</div>
      `;
      card.addEventListener("click", async () => {
        $("modal-gallery").classList.remove("open");
        await selectStudioCandidate(c.index);
      });
      frag.appendChild(card);
    }
    grid.appendChild(frag);
  }
  $("gal-close").addEventListener("click", () => $("modal-gallery").classList.remove("open"));

  async function selectStudioCandidate(idx) {
    if (!api() || !state.studioCandidates.length) return;
    const res = await api().studio_select_candidate(
      idx,
      $("st-title").value,
      $("st-singer").value,
      $("st-chk-ambient").checked,
      $("st-chk-zoom2x").checked ? 2 : 1
    );
    if (res && res.ok) {
      state.studioCandIdx = res.candidate_index;
      state.studioOx = 0;
      state.studioOy = 0;
      state.studioZoom = res.zoom;
      state.studioRecZoom = res.recommended_zoom;
      state.studioHasEye = true;
      if (res.preview) $("st-preview-img").src = res.preview;
      syncSlidersFromState();
      setStudioStatus(res.status_zh, res.status_en, "ok");
      refreshStudioLabels();
    }
  }

  // ---- Python -> JS Realtime Push Handler ----
  window.__onPyEvent = function (event, data) {
    if (event === "task_busy") {
      setMainBusy(data.busy);
    } else if (event === "task_progress") {
      $("progress-fill").style.width = `${data.percent}%`;
      $("progress-pct").textContent = `${data.percent}%`;
      const k = data.mode === "cover" ? "prog_cover" : data.mode === "export" ? "prog_export" : "prog_convert";
      $("status-text").textContent = tr(k, data.idx, data.total, data.sid);
    } else if (event === "task_log") {
      appendLog(data.text, data.level || "info");
    } else if (event === "task_done") {
      if (data.scan) {
        state.scan = data.scan;
        state.checkedKeys.clear();
        renderDirInfo();
        renderSongTable();
      }
      if (data.cancelled) {
        const pct = data.total ? Math.round(((data.completed || 0) * 1000) / data.total) / 10 : 0;
        $("progress-fill").style.width = `${pct}%`;
        $("progress-pct").textContent = `${pct}%`;
        const msg = tr("done_cancelled", data.completed || 0, data.total || 0);
        renderSummaryStatus();
        showToast(msg, "warn", 4500);
      } else {
        $("progress-fill").style.width = "100%";
        if (data.failed && data.failed.length > 0) {
          const preview = data.failed.slice(0, 5).join(", ") + (data.failed.length > 5 ? "..." : "");
          const msg = tr("done_partial", data.failed.length, preview);
          $("status-text").textContent = msg;
          showToast(msg, "warn", 5000);
        } else {
          const msg = tr("done_ok", data.mode, data.out_root);
          renderSummaryStatus();
          showToast(msg, "ok", 4200);
        }
      }
    } else if (event === "studio_search_done") {
      setStudioLoading(false);
      if (!data.found) {
        state.studioCandidates = [];
        state.studioCandIdx = -1;
        refreshStudioLabels();
        setStudioStatus(tr("st_search_empty"), tr("st_search_empty"), "muted");
        showToast(tr("st_search_empty"), "warn");
        return;
      }
      state.studioCandidates = data.candidates || [];
      state.studioCandIdx = data.candidate_index || 0;
      state.studioOx = 0;
      state.studioOy = 0;
      state.studioZoom = data.zoom;
      state.studioRecZoom = data.recommended_zoom;
      state.studioHasEye = true;
      if (data.preview) $("st-preview-img").src = data.preview;
      syncSlidersFromState();
      setStudioStatus(data.status_zh, data.status_en, "ok");
      refreshStudioLabels();
    } else if (event === "studio_upscale_done") {
      setStudioLoading(false);
      if (!data.ok) {
        showToast(data.error || "Upscale failed", "err");
        return;
      }
      state.studioOx = 0;
      state.studioOy = 0;
      state.studioZoom = data.zoom;
      state.studioRecZoom = data.recommended_zoom;
      state.studioHasEye = true;
      if (data.preview) $("st-preview-img").src = data.preview;
      syncSlidersFromState();
      setStudioStatus(data.status_zh, data.status_en, "ok");
      showToast(state.lang === "en" ? data.status_en : data.status_zh, "ok");
    }
  };

  // ---- Wire All UI Event Listeners ----
  function bindEvents() {
    // Window controls
    $("win-min").addEventListener("click", () => api() && api().win_minimize());
    $("win-max").addEventListener("click", () => api() && api().win_toggle_maximize());
    $("win-close").addEventListener("click", () => api() && api().win_close());

    // Lang & Theme switchers
    $("lang-zh").addEventListener("click", () => applyLang("zh", true));
    $("lang-en").addEventListener("click", () => applyLang("en", true));
    $("theme-light").addEventListener("click", () => applyTheme("light", true));
    $("theme-dark").addEventListener("click", () => applyTheme("dark", true));

    // Directory pickers
    $("btn-pick-t1").addEventListener("click", async () => {
      const res = await api().pick_directory("t1");
      if (res && !res.cancelled && res.scan) {
        state.scan = res.scan;
        state.checkedKeys.clear();
        renderDirInfo();
        renderSongTable();
        renderSummaryStatus();
      }
    });
    $("btn-pick-t2").addEventListener("click", async () => {
      const res = await api().pick_directory("t2");
      if (res && !res.cancelled && res.scan) {
        state.scan = res.scan;
        state.checkedKeys.clear();
        renderDirInfo();
        renderSongTable();
        renderSummaryStatus();
      }
    });

    // Search & quick selection
    $("input-search").addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      $("btn-search-clear").classList.toggle("visible", !!state.searchQuery);
      renderSongTable();
    });
    $("btn-search-clear").addEventListener("click", () => {
      state.searchQuery = "";
      $("input-search").value = "";
      $("btn-search-clear").classList.remove("visible");
      renderSongTable();
    });

    $("btn-sel-missing").addEventListener("click", () => {
      state.checkedKeys.clear();
      visibleSongs().forEach((r) => { if (!r.exists) state.checkedKeys.add(r.key); });
      renderSongTable();
    });
    $("btn-sel-existing").addEventListener("click", () => {
      state.checkedKeys.clear();
      visibleSongs().forEach((r) => { if (r.exists) state.checkedKeys.add(r.key); });
      renderSongTable();
    });
    $("btn-sel-all").addEventListener("click", () => {
      visibleSongs().forEach((r) => state.checkedKeys.add(r.key));
      renderSongTable();
    });
    $("btn-sel-none").addEventListener("click", () => {
      state.checkedKeys.clear();
      renderSongTable();
    });
    $("hdr-check").addEventListener("click", () => {
      const rows = visibleSongs();
      const all = rows.length > 0 && rows.every((r) => state.checkedKeys.has(r.key));
      if (all) rows.forEach((r) => state.checkedKeys.delete(r.key));
      else rows.forEach((r) => state.checkedKeys.add(r.key));
      renderSongTable();
    });

    $("btn-refresh").addEventListener("click", async () => {
      state.scan = await api().refresh_songs();
      state.checkedKeys.clear();
      renderDirInfo();
      renderSongTable();
      renderSummaryStatus();
    });

    // Toggles
    $("chk-show-log").addEventListener("change", (e) => {
      $("tog-log-wrap").classList.toggle("on", e.target.checked);
      $("log-drawer").classList.toggle("open", e.target.checked);
    });
    $("chk-online-hd").addEventListener("change", (e) => {
      $("tog-online-wrap").classList.toggle("on", e.target.checked);
      api() && api().save_prefs({ use_online_hd: e.target.checked });
    });
    $("chk-upscale-4x").addEventListener("change", (e) => {
      $("tog-upscale-wrap").classList.toggle("on", e.target.checked);
      api() && api().save_prefs({ use_upscale_4x: e.target.checked });
    });

    // Log controls
    $("btn-log-clear").addEventListener("click", () => { $("log-body").innerHTML = ""; });
    $("btn-log-copy").addEventListener("click", async () => {
      const txt = $("log-body").innerText;
      if (txt) {
        try { await navigator.clipboard.writeText(txt); } catch (_) {}
        showToast(tr("log_copied"), "ok", 2000);
      }
    });

    // Platform filter triggers
    $("btn-platforms-main").addEventListener("click", openPlatformModal);
    $("st-btn-platforms").addEventListener("click", openPlatformModal);

    // Main Batch Actions
    $("btn-convert").addEventListener("click", async () => {
      const keys = Array.from(state.checkedKeys);
      if (!keys.length) return showToast(tr("err_no_sel"), "warn");
      const existing = (state.scan.songs || []).filter((r) => state.checkedKeys.has(r.key) && r.exists);
      if (existing.length > 0) {
        const preview = existing.slice(0, 5).map((x) => x.sid).join(", ") + (existing.length > 5 ? "..." : "");
        const ok = await showConfirm(tr("confirm_overwrite_title"), tr("confirm_overwrite_msg", existing.length, preview));
        if (!ok) return;
      }
      $("progress-fill").style.width = "0%";
      const res = await api().start_convert(keys);
      if (res && !res.ok) showToast(tr(`err_${res.code}`) || tr("err_busy"), "warn");
    });

    $("btn-rebuild").addEventListener("click", async () => {
      const keys = Array.from(state.checkedKeys);
      const res = await api().start_rebuild_covers(keys);
      if (res && !res.ok) {
        const m = res.code === "no_existing_selection" ? tr("err_no_exist_sel") : res.code === "no_t2_dir" ? tr("err_no_t2") : tr("err_busy");
        showToast(m, "warn");
      } else {
        $("progress-fill").style.width = "0%";
      }
    });

    $("btn-export").addEventListener("click", async () => {
      const keys = Array.from(state.checkedKeys);
      const res = await api().start_export(keys);
      if (res && !res.ok) {
        showToast(res.code === "no_pack_selection" ? tr("err_no_pack_sel") : tr("err_busy"), "warn");
      } else {
        $("progress-fill").style.width = "0%";
      }
    });

    $("btn-stop-task").addEventListener("click", async () => {
      if (!api() || !state.busy) return;
      const stopBtn = $("btn-stop-task");
      stopBtn.disabled = true;
      $("btn-stop-label").textContent = tr("act_stopping");
      $("status-text").textContent = tr("stopping_status");
      await api().cancel_task();
    });

    $("btn-open-studio").addEventListener("click", () => {
      let initSid = null;
      if (state.focusedKey) {
        const hit = (state.scan.songs || []).find((r) => r.key === state.focusedKey && r.exists);
        if (hit) initSid = hit.sid;
      }
      if (!initSid && state.checkedKeys.size > 0) {
        const hit = (state.scan.songs || []).find((r) => state.checkedKeys.has(r.key) && r.exists);
        if (hit) initSid = hit.sid;
      }
      openStudio(initSid);
    });

    // Studio Navigation
    $("btn-studio-back").addEventListener("click", closeStudio);
    $("st-prev").addEventListener("click", () => studioLoadByIndex(state.studioIndex - 1));
    $("st-next").addEventListener("click", () => studioLoadByIndex(state.studioIndex + 1));
    $("st-song-select").addEventListener("change", (e) => studioLoadByIndex(parseInt(e.target.value, 10)));

    // Studio Toggles
    $("st-chk-ambient").addEventListener("change", (e) => {
      $("st-tog-ambient").classList.toggle("on", e.target.checked);
      requestStudioRender(false);
    });
    $("st-chk-zoom2x").addEventListener("change", (e) => {
      $("st-tog-zoom2x").classList.toggle("on", e.target.checked);
      syncPreviewZoomClass();
      requestStudioRender(false);
    });

    // Studio Text inputs (debounced live render)
    let txtTimer = null;
    const onTextInput = () => {
      clearTimeout(txtTimer);
      txtTimer = setTimeout(() => requestStudioRender(false), 140);
    };
    $("st-title").addEventListener("input", onTextInput);
    $("st-singer").addEventListener("input", onTextInput);

    // Studio Sliders + Double-click Reset
    $("st-sl-ox").addEventListener("input", (e) => {
      state.studioOx = parseFloat(e.target.value);
      syncSlidersFromState();
      showHud();
      requestStudioRender(true);
    });
    $("st-sl-oy").addEventListener("input", (e) => {
      state.studioOy = parseFloat(e.target.value);
      syncSlidersFromState();
      showHud();
      requestStudioRender(true);
    });
    $("st-sl-zoom").addEventListener("input", (e) => {
      state.studioZoom = parseFloat(e.target.value);
      syncSlidersFromState();
      showHud();
      requestStudioRender(true);
    });

    const resetOx = () => { state.studioOx = 0; syncSlidersFromState(); requestStudioRender(false); };
    const resetOy = () => { state.studioOy = 0; syncSlidersFromState(); requestStudioRender(false); };
    const resetZoom = () => { state.studioZoom = state.studioRecZoom; syncSlidersFromState(); requestStudioRender(false); };
    $("st-sl-ox").addEventListener("dblclick", resetOx);
    $("st-val-ox").addEventListener("dblclick", resetOx);
    $("st-sl-oy").addEventListener("dblclick", resetOy);
    $("st-val-oy").addEventListener("dblclick", resetOy);
    $("st-sl-zoom").addEventListener("dblclick", resetZoom);
    $("st-val-zoom").addEventListener("dblclick", resetZoom);

    // Studio Stage Drag & Wheel Zoom
    const stage = $("st-stage");
    let dragCtx = null;
    stage.addEventListener("mousedown", (e) => {
      if (e.button !== 0 || !state.studioHasEye) return;
      const imgEl = $("st-preview-img");
      const dispW = imgEl.getBoundingClientRect().width || 540;
      const factor = dispW / 540.0;
      dragCtx = { sx: e.clientX, sy: e.clientY, ox: state.studioOx, oy: state.studioOy, factor };
      stage.classList.add("dragging");
      e.preventDefault();
    });
    window.addEventListener("mousemove", (e) => {
      if (!dragCtx) return;
      state.studioOx = Math.max(-260, Math.min(260, Math.round(dragCtx.ox + (e.clientX - dragCtx.sx) / dragCtx.factor)));
      state.studioOy = Math.max(-180, Math.min(180, Math.round(dragCtx.oy + (e.clientY - dragCtx.sy) / dragCtx.factor)));
      syncSlidersFromState();
      showHud();
      requestStudioRender(true);
    });
    window.addEventListener("mouseup", () => {
      if (!dragCtx) return;
      dragCtx = null;
      stage.classList.remove("dragging");
      requestStudioRender(false);
    });
    stage.addEventListener("wheel", (e) => {
      if (!state.studioHasEye) return;
      e.preventDefault();
      const delta = e.deltaY < 0 ? 0.05 : -0.05;
      state.studioZoom = Math.max(0.25, Math.min(4.0, Math.round((state.studioZoom + delta) * 100) / 100));
      syncSlidersFromState();
      showHud();
      requestStudioRender(true);
    }, { passive: false });

    // Studio Tools
    $("st-btn-search").addEventListener("click", async () => {
      const res = await api().studio_search_online(
        $("st-title").value,
        $("st-singer").value,
        $("st-chk-ambient").checked,
        $("st-chk-zoom2x").checked ? 2 : 1
      );
      if (res && !res.ok) {
        if (res.code === "no_platforms") showToast(tr("plat_need_one"), "warn");
        return;
      }
      setStudioLoading(true, tr("st_searching", res.platform_count));
      setStudioStatus(tr("st_searching", res.platform_count), tr("st_searching", res.platform_count), "busy");
    });

    $("st-btn-next-cand").addEventListener("click", () => {
      if (state.studioCandidates.length > 1) selectStudioCandidate(state.studioCandIdx + 1);
    });
    $("st-btn-gallery").addEventListener("click", openGalleryModal);

    $("st-btn-upscale").addEventListener("click", async () => {
      const res = await api().studio_upscale_4x(
        $("st-title").value,
        $("st-singer").value,
        $("st-chk-ambient").checked,
        $("st-chk-zoom2x").checked ? 2 : 1
      );
      if (res && !res.ok) {
        showToast(tr("st_no_local"), "warn");
        return;
      }
      setStudioLoading(true, tr("st_upscaling", res.engine || state.upscaleEngine));
    });

    $("st-btn-restore").addEventListener("click", async () => {
      const res = await api().studio_restore_local(
        $("st-title").value,
        $("st-singer").value,
        $("st-chk-ambient").checked,
        $("st-chk-zoom2x").checked ? 2 : 1
      );
      if (!res || !res.ok) return showToast(tr("st_no_local"), "warn");
      state.studioOx = 0;
      state.studioOy = 0;
      state.studioZoom = res.zoom;
      state.studioRecZoom = res.recommended_zoom;
      state.studioHasEye = true;
      if (res.preview) $("st-preview-img").src = res.preview;
      syncSlidersFromState();
      setStudioStatus(res.status_zh, res.status_en, "ok");
    });

    $("st-btn-pick").addEventListener("click", async () => {
      const res = await api().studio_pick_local_image(
        $("st-title").value,
        $("st-singer").value,
        $("st-chk-ambient").checked,
        $("st-chk-zoom2x").checked ? 2 : 1
      );
      if (!res || res.cancelled || !res.ok) return;
      state.studioOx = 0;
      state.studioOy = 0;
      state.studioZoom = res.zoom;
      state.studioRecZoom = res.recommended_zoom;
      state.studioHasEye = true;
      if (res.preview) $("st-preview-img").src = res.preview;
      syncSlidersFromState();
      setStudioStatus(res.status_zh, res.status_en, "ok");
    });

    $("st-btn-google").addEventListener("click", async () => {
      await api().studio_open_web_search("google", $("st-title").value, $("st-singer").value);
      showToast(tr("st_opened_google"), "ok", 3800);
    });
    $("st-btn-baidu").addEventListener("click", async () => {
      await api().studio_open_web_search("baidu", $("st-title").value, $("st-singer").value);
      showToast(tr("st_opened_baidu"), "ok", 3800);
    });

    const doPaste = async () => {
      const res = await api().studio_paste_clipboard(
        $("st-title").value,
        $("st-singer").value,
        $("st-chk-ambient").checked,
        $("st-chk-zoom2x").checked ? 2 : 1
      );
      if (!res || !res.ok) {
        showToast(res && res.code === "empty" ? tr("st_clip_empty") : (res?.error || "Paste failed"), "warn");
        return;
      }
      state.studioOx = 0;
      state.studioOy = 0;
      state.studioZoom = res.zoom;
      state.studioRecZoom = res.recommended_zoom;
      state.studioHasEye = true;
      if (res.preview) $("st-preview-img").src = res.preview;
      syncSlidersFromState();
      setStudioStatus(res.status_zh, res.status_en, "ok");
      showToast(state.lang === "en" ? res.status_en : res.status_zh, "ok");
    };
    $("st-btn-paste").addEventListener("click", doPaste);

    $("st-btn-reset").addEventListener("click", () => {
      state.studioOx = 0;
      state.studioOy = 0;
      state.studioZoom = state.studioRecZoom;
      syncSlidersFromState();
      requestStudioRender(false);
    });

    $("st-btn-save").addEventListener("click", async () => {
      setStudioLoading(true, tr("st_saving"));
      const res = await api().studio_save_pak(
        $("st-title").value,
        $("st-singer").value,
        state.studioOx,
        state.studioOy,
        state.studioZoom,
        $("st-chk-ambient").checked
      );
      setStudioLoading(false);
      if (!res || !res.ok) {
        showToast(res?.error || "Save failed", "err");
        return;
      }
      setStudioStatus(res.status_zh, res.status_en, "ok");
      showToast(state.lang === "en" ? res.status_en : res.status_zh, "ok");
    });

    // Global Keyboard Shortcuts
    window.addEventListener("keydown", (e) => {
      const tag = (e.target && e.target.tagName) || "";
      const inInput = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";

      if (e.key === "Escape") {
        if ($("modal-gallery").classList.contains("open")) {
          $("modal-gallery").classList.remove("open");
        } else if ($("modal-platforms").classList.contains("open")) {
          $("modal-platforms").classList.remove("open");
        } else if ($("modal-confirm").classList.contains("open")) {
          $("cfm-cancel").click();
        } else if (state.studioOpen) {
          closeStudio();
        }
        return;
      }

      if (!state.studioOpen) return;
      if (e.key === "PageUp") {
        e.preventDefault();
        studioLoadByIndex(state.studioIndex - 1);
      } else if (e.key === "PageDown") {
        e.preventDefault();
        studioLoadByIndex(state.studioIndex + 1);
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "v" && !inInput) {
        e.preventDefault();
        doPaste();
      }
    });
  }

  // ---- Boot ----
  async function boot() {
    bindEvents();
    const init = await api().get_initial_state();
    const cfg = init.config || {};
    state.platforms = init.platforms || [];
    state.enabledPlatforms = new Set(cfg.enabled_platforms || state.platforms.map((p) => p.id));
    state.upscaleEngine = init.upscale_engine || "4x";
    state.scan = init.scan || state.scan;

    setToggleVisual("tog-online-wrap", "chk-online-hd", cfg.use_online_hd !== false);
    setToggleVisual("tog-upscale-wrap", "chk-upscale-4x", cfg.use_upscale_4x !== false);
    applyTheme(cfg.theme || "light", false);
    applyLang(cfg.lang || "zh", false);
    setMainBusy(init.busy);

    if (init.auto_open_studio) {
      openStudio(null, init.auto_open_studio);
    }
  }

  window.addEventListener("pywebviewready", boot);
})();
