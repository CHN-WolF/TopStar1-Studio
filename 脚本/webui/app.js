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
      st_t2_only: "仅2代",
      empty_list: "暂无歌曲数据，请先选择有效的 1代 游戏目录",
      act_convert: "转换选中到 2代 Music",
      act_rebuild: "仅重生成选中歌曲封面",
      act_export: "导出为 1代标准单曲",
      act_studio: "封面微调预览...",
      act_stop: "停止任务",
      act_stopping: "正在停止...",
      stopping_status: "正在中止任务，等待当前歌曲处理完成...",
      done_cancelled: (done, total) => `任务已中止（已完成 ${done}/${total} 首）`,
      show_log: "运行日志",
      opt_online_hd: "联网获取高清封面",
      opt_upscale_4x: (eng) => `4倍超清兜底（${eng}）`,
      btn_platforms_main: (a, t) => `搜索平台 (${a}/${t})`,
      btn_platforms_studio: (a, t) => `平台 (${a}/${t})`,
      scan_summary: (tot, miss, ex) => `共 ${tot} 首 · 未转换 ${miss} · 已存在 ${ex}`,
      select_dirs_hint: "请选择 1代 和 2代 游戏目录",
      t2_ready_badge: "Music 已就绪",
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
      st_save_preset: "保存封面预设",
      st_searching: (n) => `正在 ${n} 个平台并发搜索并视觉去重...`,
      st_upscaling: (eng) => `正在执行 4倍超清放大（${eng}）...`,
      st_saving: "正在 4倍超采样渲染并写入 pak...",
      st_saving_preset: "正在 4倍超采样渲染并保存封面预设...",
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
      gal_current: "当前",
      cancel: "取消",
      confirm: "确认",
      save_apply: "确定保存",
      loading: "加载中...",
      dp_title_t1: "选择 1代游戏目录",
      dp_title_t2: "选择 2代游戏目录",
      dp_up: "上一级 (Backspace)",
      dp_go: "前往",
      dp_select: "选择此文件夹",
      dp_native: "系统弹窗...",
      dp_places: "快捷位置",
      dp_computer: "此电脑",
      dp_local_disk: "本地磁盘",
      dp_match_t1: "1代目录",
      dp_match_t2: "2代目录",
      dp_empty: "此目录下没有子文件夹，可直接点击右下角“选择此文件夹”",
      dp_denied: "没有权限访问此目录",
      dp_not_found: "路径不存在，请检查后重试",
      dp_need_folder: "请先进入或选择一个有效文件夹",
      dp_status_ok_t1: (p) => `已识别：${p}`,
      dp_status_ok_t2: "已识别：Music 已就绪",
      dp_status_unrec_t1: "未识别到 Pack / Addsong",
      dp_status_unrec_t2: "未识别到 Music 目录",
      tip_back: "返回主界面 (Esc)",
      tip_theme_light: "切换到浅色模式",
      tip_theme_dark: "切换到深色模式",
      win_min: "最小化",
      win_max: "最大化",
      win_restore: "还原窗口",
      win_close: "关闭",
      tip_clear_search: "清空搜索",
      tip_toggle_all: "全选 / 取消全选当前列表",
      tip_sort_col: "点击按此列排序（升序 / 降序，默认按歌曲 ID）",
      // Task messages
      err_no_t2: "请先选择有效的 2代游戏目录（需包含 Music 文件夹）",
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
      row_edit_cover: "微调封面",
      tip_row_edit_cover: "打开封面高清微调预览",
      tip_st_save: "保存并写入 pak (Ctrl+S)",
      tip_st_save_preset: "保存当前微调参数与底图，转换到 2代 时自动应用 (Ctrl+S)",
      confirm_discard_studio_title: "放弃未保存的封面修改？",
      confirm_discard_studio_msg: "当前封面还有未写入 pak 的调整，继续切换将丢失这些修改。",
      confirm_discard_studio_preset_msg: "当前封面还有未保存的调整，继续切换将丢失这些修改。",
      discard_continue: "放弃并继续",
      drop_main_title: "释放以设置游戏目录",
      drop_main_sub: "自动识别 1代目录（Pack / Addsong）或 2代目录（Music）",
      drop_studio_title: "释放以替换封面底图",
      drop_studio_sub: "支持 PNG / JPG / BMP / WebP 图片文件",
      drop_applied_t1: "已识别并更新 1代游戏目录",
      drop_applied_t2: "已识别并更新 2代游戏目录",
      drop_applied_both: "已识别并更新 1代与 2代游戏目录",
      drop_unrecognized_dir: "未识别到有效的 1代（Pack/Addsong）或 2代（Music）目录",
      drop_need_image: "请拖入 PNG / JPG / BMP / WebP 图片文件",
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
      st_t2_only: "TopStar 2 Only",
      empty_list: "No songs scanned yet. Select a valid TopStar 1 directory above.",
      act_convert: "Convert to TopStar 2 Music",
      act_rebuild: "Rebuild Selected Covers",
      act_export: "Export TopStar 1 Songs",
      act_studio: "Cover Preview...",
      act_stop: "Stop",
      act_stopping: "Stopping...",
      stopping_status: "Stopping after current song finishes...",
      done_cancelled: (done, total) => `Task stopped (${done}/${total} completed)`,
      show_log: "Log",
      opt_online_hd: "Online HD Covers",
      opt_upscale_4x: (eng) => `4x Upscale (${eng})`,
      btn_platforms_main: (a, t) => `Sources (${a}/${t})`,
      btn_platforms_studio: (a, t) => `Sources (${a}/${t})`,
      scan_summary: (tot, miss, ex) => `${tot} songs · ${miss} pending · ${ex} ready`,
      select_dirs_hint: "Select TopStar 1 and TopStar 2 directories",
      t2_ready_badge: "Music Ready",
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
      st_save_preset: "Save Cover Preset",
      st_searching: (n) => `Searching ${n} platforms & deduplicating visually...`,
      st_upscaling: (eng) => `Running 4x upscale (${eng})...`,
      st_saving: "Rendering 4x supersampled cover & writing PAK...",
      st_saving_preset: "Rendering 4x supersampled cover preset...",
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
      gal_current: "Active",
      cancel: "Cancel",
      confirm: "Confirm",
      save_apply: "Save",
      loading: "Loading...",
      dp_title_t1: "Select TopStar 1 Directory",
      dp_title_t2: "Select TopStar 2 Directory",
      dp_up: "Up one level (Backspace)",
      dp_go: "Go",
      dp_select: "Select Folder",
      dp_native: "System Dialog...",
      dp_places: "Quick Access",
      dp_computer: "This PC",
      dp_local_disk: "Local Disk",
      dp_match_t1: "TopStar 1",
      dp_match_t2: "TopStar 2",
      dp_empty: "No subfolders here. Click “Select Folder” below to choose this directory.",
      dp_denied: "Access denied for this directory",
      dp_not_found: "Folder path not found",
      dp_need_folder: "Please navigate into or select a valid folder first",
      dp_status_ok_t1: (p) => `Detected: ${p}`,
      dp_status_ok_t2: "Detected: Music Ready",
      dp_status_unrec_t1: "Pack / Addsong not found",
      dp_status_unrec_t2: "Music folder not found",
      tip_back: "Back to Library (Esc)",
      tip_theme_light: "Switch to Light Theme",
      tip_theme_dark: "Switch to Dark Theme",
      win_min: "Minimize",
      win_max: "Maximize",
      win_restore: "Restore",
      win_close: "Close",
      tip_clear_search: "Clear search",
      tip_toggle_all: "Toggle all visible",
      tip_sort_col: "Click to sort (Asc / Desc; default: Song ID)",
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
      row_edit_cover: "Edit Cover",
      tip_row_edit_cover: "Open HD Cover Studio for this song",
      tip_st_save: "Save & Write to PAK (Ctrl+S)",
      tip_st_save_preset: "Save cover preset (auto-applied when converting to TopStar 2) (Ctrl+S)",
      confirm_discard_studio_title: "Discard Unsaved Cover Changes?",
      confirm_discard_studio_msg: "This cover has unsaved adjustments not yet written to the PAK. Continue and discard them?",
      confirm_discard_studio_preset_msg: "This cover has unsaved adjustments. Continue and discard them?",
      discard_continue: "Discard & Continue",
      drop_main_title: "Release to Set Game Directory",
      drop_main_sub: "Auto-detects TopStar 1 (Pack / Addsong) or TopStar 2 (Music) folder",
      drop_studio_title: "Release to Replace Cover Artwork",
      drop_studio_sub: "Supports PNG, JPG, BMP, and WebP images",
      drop_applied_t1: "Detected and set TopStar 1 directory",
      drop_applied_t2: "Detected and set TopStar 2 directory",
      drop_applied_both: "Detected and set TopStar 1 & 2 directories",
      drop_unrecognized_dir: "Folder not recognized as TopStar 1 (Pack/Addsong) or TopStar 2 (Music)",
      drop_need_image: "Please drop a PNG, JPG, BMP, or WebP image file",
    },
  };

  // ---- App State ----
  const state = {
    lang: "zh",
    theme: "light",
    busy: false,
    maximized: false,
    upscaleEngine: "4x",
    upscaleEngineZh: "4x",
    upscaleEngineEn: "4x",
    platforms: [],
    enabledPlatforms: new Set(),
    scan: { t1_root: "", t2_root: "", pack_name: "", addsong_name: "", t2_music: "", songs: [], total: 0, missing: 0, existing: 0 },
    checkedKeys: new Set(),
    focusedKey: null,
    lastCheckedAnchorKey: null,
    searchQuery: "",
    sortKey: "sid",
    sortDir: "asc",
    // Cover Studio state
    studioOpen: false,
    studioDirty: false,
    studioSongs: [],
    studioIndex: 0,
    studioSid: "",
    studioInT2: true,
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

  const platformLabel = (p) => (state.lang === "en" ? (p.label_en || p.label) : (p.label_zh || p.label));
  const isWebPlatform = (p) => (p.category_key ? p.category_key === "web" : p.category === "搜索引擎");
  const currentUpscaleEngine = () => (state.lang === "en" ? state.upscaleEngineEn : state.upscaleEngineZh);

  const $ = (id) => document.getElementById(id);
  const tr = (key, ...args) => {
    const dict = I18N[state.lang] || I18N.zh;
    const val = dict[key];
    return typeof val === "function" ? val(...args) : (val ?? key);
  };

  const api = () => window.pywebview && window.pywebview.api;

  // ---- Interactive Dismissible Toast & Focus-Managed Modals ----
  function showToast(message, kind = "ok", duration = 3600) {
    const stack = $("toast-stack");
    const el = document.createElement("div");
    el.className = `toast ${kind}`;
    const iconSvg = kind === "ok"
      ? '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>'
      : kind === "err"
        ? '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>'
        : '<svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>';

    el.innerHTML = `
      <span class="toast-icon" aria-hidden="true">${iconSvg}</span>
      <span class="toast-text">${escHtml(message)}</span>
      <button type="button" class="toast-close" aria-label="${escHtml(tr("win_close"))}">
        <svg width="11" height="11" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
          <line x1="2.5" y1="2.5" x2="9.5" y2="9.5"/><line x1="9.5" y1="2.5" x2="2.5" y2="9.5"/>
        </svg>
      </button>
    `;

    let timer = null;
    let dismissed = false;
    const dismiss = () => {
      if (dismissed) return;
      dismissed = true;
      if (timer) clearTimeout(timer);
      el.style.opacity = "0";
      el.style.transform = "translateY(4px)";
      el.style.transition = "opacity 0.16s ease, transform 0.16s ease";
      setTimeout(() => el.remove(), 170);
    };
    el.querySelector(".toast-close").addEventListener("click", dismiss);
    el.addEventListener("mouseenter", () => { if (timer) clearTimeout(timer); });
    el.addEventListener("mouseleave", () => { timer = setTimeout(dismiss, 2400); });
    stack.appendChild(el);
    while (stack.children.length > 4) {
      stack.firstElementChild.remove();
    }
    const baseMs = kind === "err" ? Math.max(duration, 5200) : duration;
    timer = setTimeout(dismiss, baseMs);
  }

  let lastModalFocus = null;
  function rememberModalFocus() {
    lastModalFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  }
  function restoreModalFocus() {
    if (lastModalFocus && document.contains(lastModalFocus)) {
      try { lastModalFocus.focus(); } catch (_) {}
    }
    lastModalFocus = null;
  }

  let confirmResolve = null;
  function closeConfirm(result) {
    $("modal-confirm").classList.remove("open");
    const fn = confirmResolve;
    confirmResolve = null;
    restoreModalFocus();
    if (fn) fn(result);
  }
  function showConfirm(title, message, options = {}) {
    return new Promise((resolve) => {
      rememberModalFocus();
      confirmResolve = resolve;
      $("cfm-title").textContent = title;
      $("cfm-msg").textContent = message;
      const okBtn = $("cfm-ok");
      okBtn.textContent = options.okText || tr("confirm");
      okBtn.className = options.danger ? "btn btn-danger" : "btn btn-primary";
      $("modal-confirm").classList.add("open");
      requestAnimationFrame(() => {
        const focusEl = options.danger ? $("cfm-cancel") : okBtn;
        if (focusEl) focusEl.focus();
      });
    });
  }
  $("cfm-cancel").addEventListener("click", () => closeConfirm(false));
  $("cfm-ok").addEventListener("click", () => closeConfirm(true));
  $("modal-confirm").addEventListener("click", (e) => {
    if (e.target === $("modal-confirm")) closeConfirm(false);
  });

  // ---- Theme & Language Hot-Switching ----
  function applyTheme(theme, persist = false) {
    state.theme = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", state.theme);
    $("theme-light").classList.toggle("active", state.theme === "light");
    $("theme-dark").classList.toggle("active", state.theme === "dark");
    if (persist && api()) api().save_prefs({ theme: state.theme });
  }

  function updateMaximizeUi(maximized) {
    state.maximized = !!maximized;
    const shell = $("app-shell");
    if (shell) shell.classList.toggle("maximized", state.maximized);
    const iMax = $("icon-max");
    const iRes = $("icon-restore");
    if (iMax) iMax.classList.toggle("hidden", state.maximized);
    if (iRes) iRes.classList.toggle("hidden", !state.maximized);
    const maxBtn = $("win-max");
    if (maxBtn) {
      const tip = state.maximized ? tr("win_restore") : tr("win_max");
      maxBtn.title = tip;
      maxBtn.setAttribute("aria-label", tip);
    }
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
    document.querySelectorAll("[data-i18n-title]").forEach((el) => {
      const k = el.getAttribute("data-i18n-title");
      const val = I18N[state.lang][k];
      if (typeof val === "string") el.title = val;
    });

    updateMaximizeUi(state.maximized);
    updateTitlebarMode();
    $("lbl-upscale-4x").textContent = tr("opt_upscale_4x", currentUpscaleEngine());
    refreshPlatformButtons();
    renderDirInfo();
    renderSongTable();
    renderSummaryStatus();
    refreshStudioLabels();
    if ($("modal-platforms").classList.contains("open")) renderPlatformModalGrid();
    if ($("modal-dirpicker").classList.contains("open")) renderDirPickerView();
    if ($("modal-gallery").classList.contains("open")) {
      $("gal-title").textContent = tr("gal_title", state.studioSid, state.studioCandidates.length);
      renderGalleryTabs();
      renderGalleryGrid();
    }
    if (persist && api()) api().save_prefs({ lang: state.lang });
  }

  function updateDropOverlayCopy() {
    const titleEl = $("drop-overlay-title");
    const subEl = $("drop-overlay-sub");
    if (!titleEl || !subEl) return;
    if (state.studioOpen) {
      titleEl.textContent = tr("drop_studio_title");
      subEl.textContent = tr("drop_studio_sub");
    } else {
      titleEl.textContent = tr("drop_main_title");
      subEl.textContent = tr("drop_main_sub");
    }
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
    updateDropOverlayCopy();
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
    const in1 = $("input-t1");
    const in2 = $("input-t2");
    in1.value = s.t1_root || "";
    in1.title = s.t1_root || "";
    in2.value = s.t2_root || "";
    in2.title = s.t2_root || "";

    const p1 = [];
    if (s.pack_name) p1.push(tr("pack_label"));
    if (s.addsong_name) p1.push(tr("addsong_label"));
    const info1 = $("info-t1");
    info1.textContent = p1.length ? p1.join(" · ") : tr("t1_unrecognized");
    info1.className = `dir-hint ${p1.length ? "ok" : (s.t1_root ? "warn" : "")}`;
    info1.title = info1.textContent;

    const info2 = $("info-t2");
    if (s.t2_music) {
      info2.textContent = tr("t2_ready_badge");
      info2.className = "dir-hint ok";
      info2.title = `${tr("t2_output_prefix")}${s.t2_music}`;
    } else {
      info2.textContent = tr("t2_unrecognized");
      info2.className = `dir-hint ${s.t2_root ? "warn" : ""}`;
      info2.title = info2.textContent;
    }
  }

  function sortedSongs(list) {
    const arr = Array.isArray(list) ? list : [];
    const key = state.sortKey;
    const dir = state.sortDir;
    if (!key || !dir) return arr;

    const mul = dir === "desc" ? -1 : 1;
    const collator = new Intl.Collator(state.lang === "en" ? "en" : "zh-CN", {
      numeric: true,
      sensitivity: "base",
    });

    return arr
      .map((row, idx) => ({ row, idx }))
      .sort((a, b) => {
        const ra = a.row;
        const rb = b.row;
        let cmp = 0;

        if (key === "sid") {
          cmp = collator.compare(ra.sid || "", rb.sid || "") * mul;
        } else if (key === "title" || key === "singer") {
          const va = (ra[key] || "").trim();
          const vb = (rb[key] || "").trim();
          if (!va && !vb) cmp = 0;
          else if (!va) return 1; // Always place empty values at the bottom
          else if (!vb) return -1;
          else cmp = collator.compare(va, vb) * mul;
        } else if (key === "source") {
          const sa = ra.source === "pack" ? 0 : 1;
          const sb = rb.source === "pack" ? 0 : 1;
          cmp = (sa - sb) * mul;
        } else if (key === "status") {
          const ea = ra.exists ? 1 : 0; // Asc: 未转换 first, then 2代已存在
          const eb = rb.exists ? 1 : 0;
          cmp = (ea - eb) * mul;
        }
        return cmp !== 0 ? cmp : a.idx - b.idx;
      })
      .map((x) => x.row);
  }

  function syncSortHeaderUi() {
    document.querySelectorAll(".song-table thead th.sortable").forEach((th) => {
      const k = th.dataset.sort;
      const isActive = !!k && k === state.sortKey && (state.sortDir === "asc" || state.sortDir === "desc");
      th.classList.toggle("sort-asc", isActive && state.sortDir === "asc");
      th.classList.toggle("sort-desc", isActive && state.sortDir === "desc");
      th.setAttribute(
        "aria-sort",
        isActive ? (state.sortDir === "asc" ? "ascending" : "descending") : "none"
      );
    });
  }

  function toggleColumnSort(key) {
    if (!key) return;
    if (state.sortKey !== key) {
      state.sortKey = key;
      state.sortDir = "asc";
    } else if (state.sortDir === "asc") {
      state.sortDir = "desc";
    } else {
      state.sortKey = "sid";
      state.sortDir = "asc";
    }
    syncSortHeaderUi();
    renderSongTable();
    if (api()) api().save_prefs({ sort_key: state.sortKey, sort_dir: state.sortDir });
  }

  function visibleSongs() {
    const kw = state.searchQuery.trim().toLowerCase();
    const list = state.scan.songs || [];
    const filtered = !kw
      ? list
      : list.filter(
          (r) =>
            r.sid.toLowerCase().includes(kw) ||
            (r.title || "").toLowerCase().includes(kw) ||
            (r.singer || "").toLowerCase().includes(kw)
        );
    return sortedSongs(filtered);
  }

  function syncTableRowStates() {
    const tbody = $("song-tbody");
    const trNodes = tbody.children;
    let visibleCount = 0;
    let visibleChecked = 0;

    for (let i = 0; i < trNodes.length; i++) {
      const trEl = trNodes[i];
      const key = trEl.dataset.key;
      if (!key) continue;
      visibleCount++;
      const isChecked = state.checkedKeys.has(key);
      if (isChecked) visibleChecked++;
      const isFocused = state.focusedKey === key;
      trEl.classList.toggle("checked", isChecked);
      trEl.classList.toggle("focused", isFocused);
      trEl.setAttribute("aria-selected", isChecked ? "true" : "false");
      const chkEl = trEl.querySelector(".chk");
      if (chkEl) {
        chkEl.classList.toggle("checked", isChecked);
        chkEl.setAttribute("aria-checked", isChecked ? "true" : "false");
      }
    }

    const allVisChecked = visibleCount > 0 && visibleChecked === visibleCount;
    const hdrChk = $("hdr-check");
    hdrChk.classList.toggle("checked", allVisChecked);
    hdrChk.setAttribute("aria-checked", allVisChecked ? "true" : "false");
    const selCount = state.checkedKeys.size;
    $("sel-count-pill").innerHTML = tr("checked_count", selCount);
    const convertLbl = $("btn-convert-label");
    if (convertLbl) {
      convertLbl.textContent = selCount > 0 ? `${tr("act_convert")} (${selCount})` : tr("act_convert");
    }
  }

  function toggleRowSelection(key, shiftKey = false) {
    const rows = visibleSongs();
    const targetIdx = rows.findIndex((r) => r.key === key);
    if (targetIdx < 0) return;

    state.focusedKey = key;
    if (shiftKey && state.lastCheckedAnchorKey) {
      const anchorIdx = rows.findIndex((r) => r.key === state.lastCheckedAnchorKey);
      if (anchorIdx >= 0) {
        const shouldCheck = !state.checkedKeys.has(key);
        const start = Math.min(anchorIdx, targetIdx);
        const end = Math.max(anchorIdx, targetIdx);
        for (let i = start; i <= end; i++) {
          if (shouldCheck) state.checkedKeys.add(rows[i].key);
          else state.checkedKeys.delete(rows[i].key);
        }
        syncTableRowStates();
        return;
      }
    }

    if (state.checkedKeys.has(key)) state.checkedKeys.delete(key);
    else state.checkedKeys.add(key);
    state.lastCheckedAnchorKey = key;
    syncTableRowStates();
  }

  function renderSongTable() {
    const rows = visibleSongs();
    const tbody = $("song-tbody");
    $("empty-state").style.display = rows.length ? "none" : "block";

    const editLabel = tr("row_edit_cover");
    const editTip = tr("tip_row_edit_cover");
    const frag = document.createDocumentFragment();
    for (const r of rows) {
      const trEl = document.createElement("tr");
      const isChecked = state.checkedKeys.has(r.key);
      if (isChecked) trEl.classList.add("checked");
      if (state.focusedKey === r.key) trEl.classList.add("focused");
      trEl.classList.add("has-studio");
      trEl.dataset.key = r.key;
      trEl.dataset.sid = r.sid;
      trEl.dataset.exists = r.exists ? "1" : "0";
      trEl.tabIndex = 0;
      trEl.setAttribute("aria-selected", isChecked ? "true" : "false");

      const srcText = r.source === "pack" ? tr("src_pack") : tr("src_addsong");
      const stText = r.exists ? tr("status_exist") : tr("status_missing");
      const stCls = r.exists ? "is-exist" : "is-missing";
      const hasSinger = !!(r.singer && r.singer.trim());
      const quickBtnHtml = `<button type="button" class="row-studio-btn" title="${escHtml(editTip)}"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg><span>${escHtml(editLabel)}</span></button>`;

      trEl.innerHTML = `
        <td class="col-check">
          <span class="chk ${isChecked ? "checked" : ""}" role="checkbox" aria-checked="${isChecked ? "true" : "false"}">
            <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="2 6.5 4.8 9.2 10 3"/></svg>
          </span>
        </td>
        <td class="sid-cell" title="${escHtml(r.sid)}">${escHtml(r.sid)}</td>
        <td class="title-cell" title="${escHtml(r.title)}">${escHtml(r.title)}</td>
        <td class="singer-cell ${hasSinger ? "" : "is-empty"}" title="${escHtml(r.singer)}">${escHtml(hasSinger ? r.singer : "—")}</td>
        <td class="col-source" title="${escHtml(srcText)}"><span class="src-tag">${escHtml(srcText)}</span></td>
        <td class="col-status"><span class="status-tag ${stCls}">${escHtml(stText)}</span>${quickBtnHtml}</td>
      `;

      const quickBtn = trEl.querySelector(".row-studio-btn");
      if (quickBtn) {
        quickBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          state.focusedKey = r.key;
          syncTableRowStates();
          openStudio(r.sid);
        });
      }

      trEl.addEventListener("click", (e) => {
        toggleRowSelection(r.key, e.shiftKey);
      });
      trEl.addEventListener("dblclick", (e) => {
        if (e.target.closest(".col-check") || e.target.closest(".row-studio-btn")) return;
        openStudio(r.sid);
      });
      frag.appendChild(trEl);
    }
    tbody.innerHTML = "";
    tbody.appendChild(frag);
    syncTableRowStates();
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
    const track = $("progress-track");
    if (track && state.busy) track.classList.add("active");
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

  function studioSongOptionLabel(s) {
    if (!s) return "";
    if (s.in_t2 === false) return `${s.sid} (${tr("status_missing")})`;
    if (s.in_t1 === false) return `${s.sid} (${tr("st_t2_only")})`;
    return s.sid;
  }

  function refreshStudioSaveButton() {
    const btn = $("st-btn-save");
    if (!btn) return;
    const lblKey = state.studioInT2 ? "st_save" : "st_save_preset";
    const tipKey = state.studioInT2 ? "tip_st_save" : "tip_st_save_preset";
    btn.title = tr(tipKey);
    const lblSpan = btn.querySelector("[data-i18n]");
    if (lblSpan) lblSpan.textContent = tr(lblKey);
  }

  function refreshStudioLabels() {
    if (!state.studioOpen) return;
    $("st-status-text").textContent = state.lang === "en" ? state.studioStatusEn : state.studioStatusZh;
    refreshStudioSaveButton();
    const sel = $("st-song-select");
    if (sel && sel.options.length === state.studioSongs.length) {
      for (let i = 0; i < state.studioSongs.length; i++) {
        sel.options[i].textContent = studioSongOptionLabel(state.studioSongs[i]);
      }
    }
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

  function setStudioDirty(dirty) {
    state.studioDirty = !!dirty;
    const saveBtn = $("st-btn-save");
    if (saveBtn) saveBtn.classList.toggle("has-unsaved", state.studioDirty);
  }

  async function confirmLeaveStudioIfDirty() {
    if (!state.studioOpen || !state.studioDirty) return true;
    return await showConfirm(
      tr("confirm_discard_studio_title"),
      tr(state.studioInT2 ? "confirm_discard_studio_msg" : "confirm_discard_studio_preset_msg"),
      { okText: tr("discard_continue"), danger: true }
    );
  }

  function applyStudioSongState(st) {
    if (!st || !st.ok) return;
    state.studioIndex = st.index;
    state.studioSid = st.sid;
    state.studioInT2 = st.in_t2 !== false;
    state.studioOx = st.offset_x || 0;
    state.studioOy = st.offset_y || 0;
    state.studioZoom = st.zoom || 1.0;
    state.studioRecZoom = st.recommended_zoom || 1.0;
    state.studioHasEye = !!st.has_eyecatch;
    state.studioHasLocal = !!st.has_local;
    state.studioCandidates = [];
    state.studioCandIdx = -1;
    setStudioDirty(false);

    if (typeof st.ambient_fill === "boolean") {
      setToggleVisual("st-tog-ambient", "st-chk-ambient", st.ambient_fill);
    }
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
    const orderedSids = sortedSongs(state.scan.songs || []).map((r) => r.sid);
    const res = await api().studio_open(
      initialSid,
      customTarget,
      $("st-chk-ambient").checked,
      $("st-chk-zoom2x").checked ? 2 : 1,
      orderedSids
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
      opt.textContent = studioSongOptionLabel(s);
      sel.appendChild(opt);
    });

    state.studioOpen = true;
    if (api().set_studio_active) api().set_studio_active(true);
    $("studio-overlay").classList.add("open");
    $("studio-overlay").setAttribute("aria-hidden", "false");
    syncPreviewZoomClass();
    updateTitlebarMode();
    applyStudioSongState(res.state);
  }

  function closeStudio() {
    state.studioOpen = false;
    setStudioDirty(false);
    if (api() && api().set_studio_active) api().set_studio_active(false);
    $("studio-overlay").classList.remove("open");
    $("studio-overlay").setAttribute("aria-hidden", "true");
    updateTitlebarMode();
  }

  async function requestCloseStudio() {
    if (!(await confirmLeaveStudioIfDirty())) return;
    closeStudio();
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
    if (target === state.studioIndex) return;
    if (!(await confirmLeaveStudioIfDirty())) {
      $("st-song-select").value = String(state.studioIndex);
      return;
    }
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
    rememberModalFocus();
    draftPlatforms = new Set(state.enabledPlatforms);
    renderPlatformModalGrid();
    $("modal-platforms").classList.add("open");
    requestAnimationFrame(() => $("plat-save").focus());
  }
  function closePlatformModal() {
    $("modal-platforms").classList.remove("open");
    restoreModalFocus();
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
      item.tabIndex = 0;
      item.setAttribute("role", "checkbox");
      item.setAttribute("aria-checked", checked ? "true" : "false");
      item.innerHTML = `
        <span class="chk ${checked ? "checked" : ""}">
          <svg width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="2 6.5 4.8 9.2 10 3"/></svg>
        </span>
        <span>${escHtml(platformLabel(p))}</span>
      `;
      const toggleItem = () => {
        if (draftPlatforms.has(p.id)) draftPlatforms.delete(p.id);
        else draftPlatforms.add(p.id);
        const nowChecked = draftPlatforms.has(p.id);
        item.classList.toggle("checked", nowChecked);
        item.setAttribute("aria-checked", nowChecked ? "true" : "false");
        const chk = item.querySelector(".chk");
        if (chk) chk.classList.toggle("checked", nowChecked);
        $("plat-count-lbl").textContent = tr("plat_count", draftPlatforms.size, state.platforms.length);
      };
      item.addEventListener("click", toggleItem);
      item.addEventListener("keydown", (e) => {
        if (e.key === " " || e.key === "Enter") {
          e.preventDefault();
          toggleItem();
        }
      });
      if (isWebPlatform(p)) webGrid.appendChild(item);
      else musicGrid.appendChild(item);
    }
    $("plat-count-lbl").textContent = tr("plat_count", draftPlatforms.size, state.platforms.length);
  }

  document.querySelectorAll("[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const p = btn.getAttribute("data-preset");
      if (p === "all") draftPlatforms = new Set(state.platforms.map((x) => x.id));
      else if (p === "none") draftPlatforms = new Set();
      else if (p === "music") draftPlatforms = new Set(state.platforms.filter((x) => !isWebPlatform(x)).map((x) => x.id));
      else if (p === "kr") draftPlatforms = new Set(["itunes", "ytmusic", "vibe", "melon", "genie", "youtube", "deezer", "qq", "netease"]);
      else if (p === "cn") draftPlatforms = new Set(["itunes", "ytmusic", "qq", "netease", "kugou", "kuwo", "bing", "so360"]);
      renderPlatformModalGrid();
    });
  });

  $("plat-close").addEventListener("click", closePlatformModal);
  $("plat-cancel").addEventListener("click", closePlatformModal);
  $("modal-platforms").addEventListener("click", (e) => {
    if (e.target === $("modal-platforms")) closePlatformModal();
  });
  $("plat-save").addEventListener("click", async () => {
    if (draftPlatforms.size === 0) {
      showToast(tr("plat_need_one"), "warn");
      return;
    }
    state.enabledPlatforms = new Set(draftPlatforms);
    refreshPlatformButtons();
    closePlatformModal();
    if (api()) await api().save_prefs({ enabled_platforms: Array.from(state.enabledPlatforms) });
    showToast(tr("plat_saved", state.enabledPlatforms.size, state.platforms.length), "ok");
  });

  // ---- Candidate Gallery Modal ----
  let galleryFilterPid = "all";
  function openGalleryModal() {
    if (!state.studioCandidates.length) return;
    rememberModalFocus();
    galleryFilterPid = "all";
    $("gal-title").textContent = tr("gal_title", state.studioSid, state.studioCandidates.length);
    renderGalleryTabs();
    renderGalleryGrid();
    $("modal-gallery").classList.add("open");
    requestAnimationFrame(() => {
      const scrollEl = $("gal-scroll");
      if (scrollEl) scrollEl.scrollTop = 0;
      const curCard = $("gal-grid").querySelector(".gal-card.current");
      if (curCard) curCard.scrollIntoView({ block: "nearest" });
      $("gal-close").focus();
    });
  }
  function closeGalleryModal() {
    $("modal-gallery").classList.remove("open");
    restoreModalFocus();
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
        const scrollEl = $("gal-scroll");
        if (scrollEl) scrollEl.scrollTop = 0;
      });
      tabs.appendChild(b);
    };
    makeTab("all", tr("gal_all", state.studioCandidates.length));
    for (const p of state.platforms) {
      if (counts[p.id]) {
        const shortName = platformLabel(p).split(" (")[0].replace("Apple Music / ", "");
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
      const isCur = c.index === state.studioCandIdx;
      const card = document.createElement("div");
      card.className = `gal-card ${isCur ? "current" : ""}`;
      card.tabIndex = 0;
      card.setAttribute("role", "button");
      const tier = state.lang === "en" ? (c.tier_label_en || c.tier_label) : c.tier_label;
      const src = state.lang === "en" ? (c.source_en || c.source) : c.source;
      const tag = tier ? `[${tier}] ` : "";
      const idxLabel = isCur ? `#${c.index + 1} · ${tr("gal_current")}` : `#${c.index + 1}`;
      const subText = c.album || c.track || "";
      card.innerHTML = `
        <div class="gal-thumb-box">
          ${c.thumb ? `<img src="${c.thumb}" loading="lazy" decoding="async" />` : ""}
          <span class="gal-badge gal-badge-idx tabular">${escHtml(idxLabel)}</span>
          ${c.size ? `<span class="gal-badge gal-badge-res tabular">${escHtml(c.size)}</span>` : ""}
        </div>
        <div class="gal-info">
          <div class="gal-meta" title="${escHtml(tag + src)}">${escHtml(tag + src)}</div>
          <div class="gal-sub" title="${escHtml(subText)}">${escHtml(subText || src)}</div>
        </div>
      `;
      const pickCard = async () => {
        closeGalleryModal();
        await selectStudioCandidate(c.index);
      };
      card.addEventListener("click", pickCard);
      card.addEventListener("keydown", (e) => {
        if (e.key === " " || e.key === "Enter") {
          e.preventDefault();
          pickCard();
        }
      });
      frag.appendChild(card);
    }
    grid.appendChild(frag);
  }
  $("gal-close").addEventListener("click", closeGalleryModal);
  $("modal-gallery").addEventListener("click", (e) => {
    if (e.target === $("modal-gallery")) closeGalleryModal();
  });

  // ---- Built-in In-App Directory Picker Modal (Zero OS Explorer 1000Hz Drag Lag) ----
  const dpState = {
    which: "t1",
    isComputer: false,
    currentPath: "",
    parentPath: "",
    selectedPath: "",
    breadcrumbs: [],
    places: [],
    drives: [],
    folders: [],
    status: { valid: false },
    errorCode: "",
  };

  function closeDirPicker() {
    $("modal-dirpicker").classList.remove("open");
    restoreModalFocus();
  }

  function formatDirPickerStatus(statusObj, which) {
    if (!statusObj) return { text: "", cls: "" };
    if (which === "t1") {
      if (statusObj.valid) {
        const parts = [];
        if (statusObj.has_pack) parts.push(tr("pack_label"));
        if (statusObj.has_addsong) parts.push(tr("addsong_label"));
        return { text: tr("dp_status_ok_t1", parts.join(" · ")), cls: "ok" };
      }
      return { text: tr("dp_status_unrec_t1"), cls: "warn" };
    }
    if (statusObj.valid) {
      return { text: tr("dp_status_ok_t2"), cls: "ok" };
    }
    return { text: tr("dp_status_unrec_t2"), cls: "warn" };
  }

  function updateDirPickerStatusUi(statusObj) {
    const el = $("dp-status");
    const targetPath = dpState.selectedPath || dpState.currentPath;
    if (!targetPath || dpState.isComputer && !dpState.selectedPath) {
      el.textContent = "";
      el.className = "dp-status";
      $("dp-select").disabled = true;
      return;
    }
    $("dp-select").disabled = false;
    const fmt = formatDirPickerStatus(statusObj, dpState.which);
    el.textContent = fmt.text;
    el.className = `dp-status ${fmt.cls}`;
    el.title = targetPath;
  }

  function renderDirPickerView() {
    $("dp-title").textContent = tr(dpState.which === "t2" ? "dp_title_t2" : "dp_title_t1");
    $("dp-path-input").value = dpState.isComputer ? "" : dpState.currentPath;
    $("dp-path-input").placeholder = dpState.isComputer ? tr("dp_computer") : "";
    $("dp-btn-up").disabled = dpState.isComputer || !dpState.parentPath;

    // Breadcrumbs
    const crumbs = $("dp-crumbs");
    crumbs.innerHTML = "";
    const addCrumb = (label, path, isActive) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = `dp-crumb ${isActive ? "active" : ""}`;
      b.textContent = label;
      b.addEventListener("click", () => loadDirPickerPath(path));
      crumbs.appendChild(b);
    };
    const addSep = () => {
      const s = document.createElement("span");
      s.className = "dp-crumb-sep";
      s.textContent = "›";
      crumbs.appendChild(s);
    };
    addCrumb(tr("dp_computer"), "__computer__", dpState.isComputer);
    dpState.breadcrumbs.forEach((c, idx) => {
      addSep();
      addCrumb(c.label, c.path, !dpState.isComputer && idx === dpState.breadcrumbs.length - 1);
    });
    crumbs.scrollLeft = crumbs.scrollWidth;

    // Sidebar (Quick Access + Drives)
    const side = $("dp-sidebar");
    side.innerHTML = "";
    const folderIcon = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>';
    const driveIcon = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="13" width="20" height="8" rx="2"/><path d="M6 17h.01M10 17h.01"/><path d="M5.45 5.11 2 13h20l-3.45-7.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/></svg>';
    const curLow = (dpState.currentPath || "").toLowerCase();

    if (dpState.places.length) {
      const hdr = document.createElement("div");
      hdr.className = "dp-side-section";
      hdr.textContent = tr("dp_places");
      side.appendChild(hdr);
      for (const pl of dpState.places) {
        const btn = document.createElement("button");
        btn.type = "button";
        const active = !dpState.isComputer && pl.path.toLowerCase() === curLow;
        btn.className = `dp-side-item ${active ? "active" : ""}`;
        const lbl = state.lang === "en" ? pl.label_en : pl.label_zh;
        btn.title = pl.path;
        btn.innerHTML = `${folderIcon}<span>${escHtml(lbl)}</span>`;
        btn.addEventListener("click", () => loadDirPickerPath(pl.path));
        side.appendChild(btn);
      }
    }

    const dHdr = document.createElement("div");
    dHdr.className = "dp-side-section";
    dHdr.textContent = tr("dp_computer");
    side.appendChild(dHdr);
    for (const d of dpState.drives) {
      const btn = document.createElement("button");
      btn.type = "button";
      const active = !dpState.isComputer && d.path.toLowerCase() === curLow;
      btn.className = `dp-side-item ${active ? "active" : ""}`;
      const lbl = d.label ? `${d.label} (${d.letter})` : `${tr("dp_local_disk")} (${d.letter})`;
      btn.title = d.path;
      btn.innerHTML = `${driveIcon}<span>${escHtml(lbl)}</span>`;
      btn.addEventListener("click", () => loadDirPickerPath(d.path));
      side.appendChild(btn);
    }

    // Folder list
    const listEl = $("dp-list");
    const emptyEl = $("dp-empty");
    listEl.innerHTML = "";
    if (!dpState.folders.length) {
      emptyEl.style.display = "block";
      emptyEl.textContent = dpState.errorCode === "access_denied" ? tr("dp_denied") : tr("dp_empty");
    } else {
      emptyEl.style.display = "none";
      const frag = document.createDocumentFragment();
      for (const f of dpState.folders) {
        const row = document.createElement("div");
        const isSel = dpState.selectedPath && dpState.selectedPath.toLowerCase() === f.path.toLowerCase();
        row.className = `dp-row ${isSel ? "selected" : ""}`;
        row.dataset.path = f.path;
        row.tabIndex = 0;
        row.setAttribute("role", "option");
        row.setAttribute("aria-selected", isSel ? "true" : "false");
        const badgeHtml = f.match
          ? `<span class="dp-match-badge">${escHtml(tr(f.match === "t2" ? "dp_match_t2" : "dp_match_t1"))}</span>`
          : "";
        const iconSvg = f.is_drive ? driveIcon : folderIcon;
        row.innerHTML = `
          <div class="dp-row-main">
            <span class="dp-row-icon">${iconSvg}</span>
            <span class="dp-row-name" title="${escHtml(f.name)}">${escHtml(f.name)}</span>
          </div>
          ${badgeHtml}
        `;
        row.addEventListener("click", async (e) => {
          e.stopPropagation();
          await selectDirPickerRow(f.path);
        });
        row.addEventListener("dblclick", (e) => {
          e.stopPropagation();
          loadDirPickerPath(f.path);
        });
        frag.appendChild(row);
      }
      listEl.appendChild(frag);
    }

    updateDirPickerStatusUi(dpState.status);
  }

  async function selectDirPickerRow(path) {
    dpState.selectedPath = path || "";
    const selLow = dpState.selectedPath.toLowerCase();
    $("dp-list").querySelectorAll(".dp-row").forEach((el) => {
      const hit = !!selLow && (el.dataset.path || "").toLowerCase() === selLow;
      el.classList.toggle("selected", hit);
      el.setAttribute("aria-selected", hit ? "true" : "false");
    });
    if (!dpState.selectedPath) {
      updateDirPickerStatusUi(dpState.status);
      return;
    }
    if (api() && api().inspect_directory) {
      const res = await api().inspect_directory(dpState.selectedPath, dpState.which);
      if (dpState.selectedPath.toLowerCase() === selLow && res && res.ok) {
        updateDirPickerStatusUi(res.status);
      }
    }
  }

  async function loadDirPickerPath(path) {
    if (!api() || !api().browse_directory) return;
    const res = await api().browse_directory(path, dpState.which);
    if (!res || !res.ok) {
      showToast(tr("dp_not_found"), "warn");
      return;
    }
    dpState.isComputer = !!res.is_computer;
    dpState.currentPath = res.path || "";
    dpState.parentPath = res.parent || "";
    dpState.selectedPath = "";
    dpState.breadcrumbs = res.breadcrumbs || [];
    dpState.places = res.places || [];
    dpState.drives = res.drives || [];
    dpState.folders = res.folders || [];
    dpState.status = res.status || { valid: false };
    dpState.errorCode = res.error_code || "";
    renderDirPickerView();
    $("dp-list-wrap").scrollTop = 0;
  }

  async function openDirPicker(which) {
    if (state.busy || !api()) return;
    dpState.which = which === "t2" ? "t2" : "t1";
    rememberModalFocus();
    await loadDirPickerPath("");
    $("modal-dirpicker").classList.add("open");
    requestAnimationFrame(() => $("dp-select").focus());
  }

  async function confirmDirPickerSelection() {
    const targetPath = dpState.selectedPath || dpState.currentPath;
    if (!targetPath || targetPath === "__computer__") {
      showToast(tr("dp_need_folder"), "warn");
      return;
    }
    const res = await api().set_directory(dpState.which, targetPath);
    if (!res || !res.ok) {
      showToast(tr("dp_not_found"), "warn");
      return;
    }
    closeDirPicker();
    if (res.scan) {
      state.scan = res.scan;
      state.checkedKeys.clear();
      state.lastCheckedAnchorKey = null;
      renderDirInfo();
      renderSongTable();
      renderSummaryStatus();
    }
  }

  $("dp-close").addEventListener("click", closeDirPicker);
  $("dp-cancel").addEventListener("click", closeDirPicker);
  $("modal-dirpicker").addEventListener("click", (e) => {
    if (e.target === $("modal-dirpicker")) closeDirPicker();
  });
  $("dp-btn-up").addEventListener("click", () => {
    if (dpState.parentPath) loadDirPickerPath(dpState.parentPath);
  });
  $("dp-btn-go").addEventListener("click", () => {
    const val = $("dp-path-input").value.trim();
    if (val) loadDirPickerPath(val);
  });
  $("dp-path-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const val = $("dp-path-input").value.trim();
      if (val) loadDirPickerPath(val);
    }
  });
  $("dp-list-wrap").addEventListener("click", (e) => {
    if (e.target === $("dp-list-wrap") || e.target === $("dp-list")) {
      selectDirPickerRow("");
    }
  });
  $("dp-select").addEventListener("click", confirmDirPickerSelection);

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
      setStudioDirty(true);
      if (res.preview) $("st-preview-img").src = res.preview;
      syncSlidersFromState();
      setStudioStatus(res.status_zh, res.status_en, "ok");
      refreshStudioLabels();
    }
  }

  // ---- Full-Window Drag & Drop Overlay Controller ----
  let dragDepth = 0;
  function hideDropOverlay() {
    dragDepth = 0;
    const ov = $("drop-overlay");
    if (ov) ov.classList.remove("active");
  }
  function initDropOverlay() {
    const hasFilePayload = (e) => {
      if (!e.dataTransfer || !e.dataTransfer.types) return false;
      return Array.from(e.dataTransfer.types).includes("Files");
    };
    document.addEventListener("dragenter", (e) => {
      if (!hasFilePayload(e)) return;
      e.preventDefault();
      dragDepth++;
      updateDropOverlayCopy();
      const ov = $("drop-overlay");
      if (ov) ov.classList.add("active");
    });
    document.addEventListener("dragover", (e) => {
      if (!hasFilePayload(e)) return;
      e.preventDefault();
      if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
    });
    document.addEventListener("dragleave", () => {
      if (dragDepth <= 0) return;
      dragDepth = Math.max(0, dragDepth - 1);
      if (dragDepth === 0) hideDropOverlay();
    });
    document.addEventListener("drop", (e) => {
      e.preventDefault();
      hideDropOverlay();
    });
  }

  async function applyStudioDroppedImage(imagePath) {
    if (!api() || !state.studioOpen || !imagePath) return;
    const res = await api().studio_apply_local_image(
      imagePath,
      $("st-title").value,
      $("st-singer").value,
      $("st-chk-ambient").checked,
      $("st-chk-zoom2x").checked ? 2 : 1
    );
    if (!res || !res.ok) return;
    state.studioOx = 0;
    state.studioOy = 0;
    state.studioZoom = res.zoom;
    state.studioRecZoom = res.recommended_zoom;
    state.studioHasEye = true;
    setStudioDirty(true);
    if (res.preview) $("st-preview-img").src = res.preview;
    syncSlidersFromState();
    setStudioStatus(res.status_zh, res.status_en, "ok");
    showToast(state.lang === "en" ? res.status_en : res.status_zh, "ok");
  }

  // ---- Python -> JS Realtime Push Handler ----
  window.__onPyEvent = function (event, data) {
    if (event === "task_busy") {
      setMainBusy(data.busy);
    } else if (event === "task_progress") {
      $("progress-track").classList.add("active");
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
        state.lastCheckedAnchorKey = null;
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
      setTimeout(() => {
        if (!state.busy) $("progress-track").classList.remove("active");
      }, 1400);
    } else if (event === "window_state") {
      updateMaximizeUi(!!data.maximized);
    } else if (event === "drop_end") {
      hideDropOverlay();
    } else if (event === "drop_dirs_applied") {
      hideDropOverlay();
      if (data.scan) {
        state.scan = data.scan;
        state.checkedKeys.clear();
        state.lastCheckedAnchorKey = null;
        renderDirInfo();
        renderSongTable();
        renderSummaryStatus();
      }
      const upd = data.updated || [];
      if (upd.includes("t1_root") && upd.includes("t2_root")) showToast(tr("drop_applied_both"), "ok");
      else if (upd.includes("t1_root")) showToast(tr("drop_applied_t1"), "ok");
      else if (upd.includes("t2_root")) showToast(tr("drop_applied_t2"), "ok");
    } else if (event === "drop_studio_image") {
      hideDropOverlay();
      if (data && data.path) applyStudioDroppedImage(data.path);
    } else if (event === "drop_result") {
      hideDropOverlay();
      if (data && !data.ok) {
        const msg = data.code === "busy" ? tr("err_busy") : tr(data.code);
        showToast(msg, "warn");
      }
    } else if (event === "studio_search_done") {
      setStudioLoading(false);
      if (!data.found) {
        state.studioCandidates = [];
        state.studioCandIdx = -1;
        refreshStudioLabels();
        setStudioStatus(I18N.zh.st_search_empty, I18N.en.st_search_empty, "muted");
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
      setStudioDirty(true);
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
      setStudioDirty(true);
      if (data.preview) $("st-preview-img").src = data.preview;
      syncSlidersFromState();
      setStudioStatus(data.status_zh, data.status_en, "ok");
      showToast(state.lang === "en" ? data.status_en : data.status_zh, "ok");
    }
  };

  // ---- Frameless Edge/Corner Window Resizing ----
  function initWindowResizing() {
    let activeResize = null;
    let pendingRect = null;
    let inFlight = false;

    async function flushRect() {
      if (inFlight || !pendingRect || !api()) return;
      inFlight = true;
      const r = pendingRect;
      pendingRect = null;
      try {
        await api().set_window_rect(r.x, r.y, r.w, r.h);
      } finally {
        inFlight = false;
        if (pendingRect) flushRect();
      }
    }

    document.querySelectorAll(".resize-handle").forEach((handle) => {
      handle.addEventListener("mousedown", async (e) => {
        if (e.button !== 0 || state.maximized || !api()) return;
        e.preventDefault();
        const rect = await api().get_window_rect();
        if (!rect || rect.maximized) return;
        activeResize = {
          edge: handle.dataset.edge,
          startX: e.screenX,
          startY: e.screenY,
          rect,
        };
      });
    });

    window.addEventListener("mousemove", (e) => {
      if (!activeResize) return;
      const dx = e.screenX - activeResize.startX;
      const dy = e.screenY - activeResize.startY;
      const edge = activeResize.edge;
      const minW = 940;
      const minH = 660;
      let { x, y, width: w, height: h } = activeResize.rect;

      if (edge.includes("e")) w = Math.max(minW, w + dx);
      if (edge.includes("s")) h = Math.max(minH, h + dy);
      if (edge.includes("w")) {
        const nextW = Math.max(minW, w - dx);
        x += w - nextW;
        w = nextW;
      }
      if (edge.includes("n")) {
        const nextH = Math.max(minH, h - dy);
        y += h - nextH;
        h = nextH;
      }
      pendingRect = { x: Math.round(x), y: Math.round(y), w: Math.round(w), h: Math.round(h) };
      flushRect();
    });

    window.addEventListener("mouseup", () => {
      activeResize = null;
    });
  }

  async function toggleMaximizeWindow() {
    if (!api()) return;
    const res = await api().win_toggle_maximize();
    if (res) updateMaximizeUi(res.maximized);
  }

  // ---- Wire All UI Event Listeners ----
  function bindEvents() {
    // Window controls & double-click titlebar maximize
    $("win-min").addEventListener("click", () => api() && api().win_minimize());
    $("win-max").addEventListener("click", toggleMaximizeWindow);
    $("win-close").addEventListener("click", async () => {
      if (!(await confirmLeaveStudioIfDirty())) return;
      if (api()) api().win_close();
    });
    document.querySelectorAll(".pywebview-drag-region").forEach((el) => {
      el.addEventListener("dblclick", toggleMaximizeWindow);
    });

    // Lang & Theme switchers
    $("lang-zh").addEventListener("click", () => applyLang("zh", true));
    $("lang-en").addEventListener("click", () => applyLang("en", true));
    $("theme-light").addEventListener("click", () => applyTheme("light", true));
    $("theme-dark").addEventListener("click", () => applyTheme("dark", true));

    // Lightweight click-shield while isolated OS folder/file dialog is open
    const dialogShield = $("dialog-shield");
    const setDialogShield = (open) => {
      if (!dialogShield) return;
      dialogShield.classList.toggle("open", !!open);
      dialogShield.setAttribute("aria-hidden", open ? "false" : "true");
    };
    if (dialogShield) {
      dialogShield.addEventListener("mousedown", (e) => {
        e.preventDefault();
        if (api() && api().focus_active_dialog) api().focus_active_dialog();
      });
    }

    // Directory pickers: smooth built-in modal by default, with optional OS System Dialog fallback
    let pickingDir = false;
    const pickNativeDir = async (which) => {
      if (state.busy || pickingDir || !api()) return;
      pickingDir = true;
      setDialogShield(true);
      try {
        const res = await api().pick_directory(which);
        if (res && !res.cancelled && res.scan) {
          state.scan = res.scan;
          state.checkedKeys.clear();
          state.lastCheckedAnchorKey = null;
          renderDirInfo();
          renderSongTable();
          renderSummaryStatus();
        }
      } finally {
        setDialogShield(false);
        pickingDir = false;
      }
    };
    $("dp-btn-native").addEventListener("click", () => {
      const w = dpState.which;
      closeDirPicker();
      pickNativeDir(w);
    });
    $("btn-pick-t1").addEventListener("click", () => openDirPicker("t1"));
    $("input-t1").addEventListener("click", () => openDirPicker("t1"));
    $("btn-pick-t2").addEventListener("click", () => openDirPicker("t2"));
    $("input-t2").addEventListener("click", () => openDirPicker("t2"));

    // Search & quick selection (incremental state updates)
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
      $("input-search").focus();
    });

    $("btn-sel-missing").addEventListener("click", () => {
      state.checkedKeys.clear();
      visibleSongs().forEach((r) => { if (!r.exists) state.checkedKeys.add(r.key); });
      syncTableRowStates();
    });
    $("btn-sel-existing").addEventListener("click", () => {
      state.checkedKeys.clear();
      visibleSongs().forEach((r) => { if (r.exists) state.checkedKeys.add(r.key); });
      syncTableRowStates();
    });
    $("btn-sel-all").addEventListener("click", () => {
      visibleSongs().forEach((r) => state.checkedKeys.add(r.key));
      syncTableRowStates();
    });
    $("btn-sel-none").addEventListener("click", () => {
      state.checkedKeys.clear();
      syncTableRowStates();
    });
    const toggleAllVisible = () => {
      const rows = visibleSongs();
      const all = rows.length > 0 && rows.every((r) => state.checkedKeys.has(r.key));
      if (all) rows.forEach((r) => state.checkedKeys.delete(r.key));
      else rows.forEach((r) => state.checkedKeys.add(r.key));
      syncTableRowStates();
    };
    $("hdr-check").addEventListener("click", toggleAllVisible);
    $("hdr-check").addEventListener("keydown", (e) => {
      if (e.key === " " || e.key === "Enter") {
        e.preventDefault();
        toggleAllVisible();
      }
    });

    // Sortable Column Headers (Asc -> Desc -> Default)
    document.querySelectorAll(".song-table thead th.sortable").forEach((th) => {
      const key = th.dataset.sort;
      th.addEventListener("click", () => toggleColumnSort(key));
      th.addEventListener("keydown", (e) => {
        if (e.key === " " || e.key === "Enter") {
          e.preventDefault();
          toggleColumnSort(key);
        }
      });
    });

    // Song Table Keyboard Navigation (Up/Down/Space/Enter + Shift Range)
    $("song-tbody").addEventListener("keydown", (e) => {
      const trEl = e.target.closest("tr");
      if (!trEl || !trEl.dataset.key) return;
      if (e.target.closest(".row-studio-btn")) return;

      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        const nextEl = e.key === "ArrowDown" ? trEl.nextElementSibling : trEl.previousElementSibling;
        if (!nextEl || !nextEl.dataset.key) return;
        state.focusedKey = nextEl.dataset.key;
        if (e.shiftKey) {
          toggleRowSelection(nextEl.dataset.key, false);
        } else {
          syncTableRowStates();
        }
        nextEl.focus();
        nextEl.scrollIntoView({ block: "nearest" });
      } else if (e.key === " ") {
        e.preventDefault();
        toggleRowSelection(trEl.dataset.key, e.shiftKey);
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (trEl.dataset.sid) {
          openStudio(trEl.dataset.sid);
        } else {
          toggleRowSelection(trEl.dataset.key, false);
        }
      }
    });

    $("btn-refresh").addEventListener("click", async () => {
      state.scan = await api().refresh_songs();
      state.checkedKeys.clear();
      state.lastCheckedAnchorKey = null;
      renderDirInfo();
      renderSongTable();
      renderSummaryStatus();
    });

    // Toggles & Log Drawer Toggle Button
    $("btn-toggle-log").addEventListener("click", () => {
      const drawer = $("log-drawer");
      const open = !drawer.classList.contains("open");
      drawer.classList.toggle("open", open);
      const btn = $("btn-toggle-log");
      btn.classList.toggle("active", open);
      btn.setAttribute("aria-pressed", open ? "true" : "false");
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
      const songs = state.scan.songs || [];
      let initSid = null;
      if (state.checkedKeys.size > 0) {
        if (state.focusedKey && state.checkedKeys.has(state.focusedKey)) {
          const hit = songs.find((r) => r.key === state.focusedKey);
          if (hit) initSid = hit.sid;
        }
        if (!initSid) {
          const vis = visibleSongs();
          const hit =
            vis.find((r) => state.checkedKeys.has(r.key)) ||
            songs.find((r) => state.checkedKeys.has(r.key));
          if (hit) initSid = hit.sid;
        }
      } else if (state.focusedKey) {
        const hit = songs.find((r) => r.key === state.focusedKey);
        if (hit) initSid = hit.sid;
      }
      openStudio(initSid);
    });

    // Studio Navigation (Guarded against unsaved edits)
    $("btn-studio-back").addEventListener("click", requestCloseStudio);
    $("st-prev").addEventListener("click", () => studioLoadByIndex(state.studioIndex - 1));
    $("st-next").addEventListener("click", () => studioLoadByIndex(state.studioIndex + 1));
    $("st-song-select").addEventListener("change", (e) => studioLoadByIndex(parseInt(e.target.value, 10)));

    // Studio Toggles
    $("st-chk-ambient").addEventListener("change", (e) => {
      $("st-tog-ambient").classList.toggle("on", e.target.checked);
      setStudioDirty(true);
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
      setStudioDirty(true);
      clearTimeout(txtTimer);
      txtTimer = setTimeout(() => requestStudioRender(false), 140);
    };
    $("st-title").addEventListener("input", onTextInput);
    $("st-singer").addEventListener("input", onTextInput);

    // Studio Sliders + Double-click Reset
    $("st-sl-ox").addEventListener("input", (e) => {
      state.studioOx = parseFloat(e.target.value);
      setStudioDirty(true);
      syncSlidersFromState();
      showHud();
      requestStudioRender(true);
    });
    $("st-sl-oy").addEventListener("input", (e) => {
      state.studioOy = parseFloat(e.target.value);
      setStudioDirty(true);
      syncSlidersFromState();
      showHud();
      requestStudioRender(true);
    });
    $("st-sl-zoom").addEventListener("input", (e) => {
      state.studioZoom = parseFloat(e.target.value);
      setStudioDirty(true);
      syncSlidersFromState();
      showHud();
      requestStudioRender(true);
    });

    const resetOx = () => { if (state.studioOx !== 0) { state.studioOx = 0; setStudioDirty(true); syncSlidersFromState(); requestStudioRender(false); } };
    const resetOy = () => { if (state.studioOy !== 0) { state.studioOy = 0; setStudioDirty(true); syncSlidersFromState(); requestStudioRender(false); } };
    const resetZoom = () => { if (state.studioZoom !== state.studioRecZoom) { state.studioZoom = state.studioRecZoom; setStudioDirty(true); syncSlidersFromState(); requestStudioRender(false); } };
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
      const nextOx = Math.max(-260, Math.min(260, Math.round(dragCtx.ox + (e.clientX - dragCtx.sx) / dragCtx.factor)));
      const nextOy = Math.max(-180, Math.min(180, Math.round(dragCtx.oy + (e.clientY - dragCtx.sy) / dragCtx.factor)));
      if (nextOx !== state.studioOx || nextOy !== state.studioOy) {
        state.studioOx = nextOx;
        state.studioOy = nextOy;
        setStudioDirty(true);
        syncSlidersFromState();
        showHud();
        requestStudioRender(true);
      }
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
      const nextZoom = Math.max(0.25, Math.min(4.0, Math.round((state.studioZoom + delta) * 100) / 100));
      if (nextZoom !== state.studioZoom) {
        state.studioZoom = nextZoom;
        setStudioDirty(true);
        syncSlidersFromState();
        showHud();
        requestStudioRender(true);
      }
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
      setStudioStatus(I18N.zh.st_searching(res.platform_count), I18N.en.st_searching(res.platform_count), "busy");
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
      const eng = state.lang === "en" ? (res.engine_en || state.upscaleEngineEn) : (res.engine_zh || res.engine || state.upscaleEngineZh);
      setStudioLoading(true, tr("st_upscaling", eng));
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
      setStudioDirty(true);
      if (res.preview) $("st-preview-img").src = res.preview;
      syncSlidersFromState();
      setStudioStatus(res.status_zh, res.status_en, "ok");
    });

    $("st-btn-pick").addEventListener("click", async () => {
      if (pickingDir || !api()) return;
      pickingDir = true;
      setDialogShield(true);
      let res = null;
      try {
        res = await api().studio_pick_local_image(
          $("st-title").value,
          $("st-singer").value,
          $("st-chk-ambient").checked,
          $("st-chk-zoom2x").checked ? 2 : 1
        );
      } finally {
        setDialogShield(false);
        pickingDir = false;
      }
      if (!res || res.cancelled || !res.ok) return;
      state.studioOx = 0;
      state.studioOy = 0;
      state.studioZoom = res.zoom;
      state.studioRecZoom = res.recommended_zoom;
      state.studioHasEye = true;
      setStudioDirty(true);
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
      setStudioDirty(true);
      if (res.preview) $("st-preview-img").src = res.preview;
      syncSlidersFromState();
      setStudioStatus(res.status_zh, res.status_en, "ok");
      showToast(state.lang === "en" ? res.status_en : res.status_zh, "ok");
    };
    $("st-btn-paste").addEventListener("click", doPaste);

    $("st-btn-reset").addEventListener("click", () => {
      if (state.studioOx !== 0 || state.studioOy !== 0 || state.studioZoom !== state.studioRecZoom) {
        state.studioOx = 0;
        state.studioOy = 0;
        state.studioZoom = state.studioRecZoom;
        setStudioDirty(true);
        syncSlidersFromState();
        requestStudioRender(false);
      }
    });

    const doSaveStudio = async () => {
      if ($("st-btn-save").disabled) return;
      setStudioLoading(true, tr(state.studioInT2 ? "st_saving" : "st_saving_preset"));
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
      setStudioDirty(false);
      setStudioStatus(res.status_zh, res.status_en, "ok");
      showToast(state.lang === "en" ? res.status_en : res.status_zh, "ok");
    };
    $("st-btn-save").addEventListener("click", doSaveStudio);

    // Global Keyboard Shortcuts
    window.addEventListener("keydown", (e) => {
      const tag = (e.target && e.target.tagName) || "";
      const inInput = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
      const dpOpen = $("modal-dirpicker").classList.contains("open");
      const modalOpen =
        dpOpen ||
        $("modal-gallery").classList.contains("open") ||
        $("modal-platforms").classList.contains("open") ||
        $("modal-confirm").classList.contains("open");

      if (e.key === "Escape") {
        if (dpOpen) {
          closeDirPicker();
        } else if ($("modal-gallery").classList.contains("open")) {
          closeGalleryModal();
        } else if ($("modal-platforms").classList.contains("open")) {
          closePlatformModal();
        } else if ($("modal-confirm").classList.contains("open")) {
          closeConfirm(false);
        } else if (state.studioOpen) {
          requestCloseStudio();
        }
        return;
      }

      if (dpOpen) {
        if (!inInput && e.key === "Backspace" && dpState.parentPath) {
          e.preventDefault();
          loadDirPickerPath(dpState.parentPath);
        } else if (!inInput && (e.key === "ArrowDown" || e.key === "ArrowUp") && dpState.folders.length) {
          e.preventDefault();
          const selLow = (dpState.selectedPath || "").toLowerCase();
          let curIdx = dpState.folders.findIndex((f) => f.path.toLowerCase() === selLow);
          if (curIdx < 0) curIdx = e.key === "ArrowDown" ? 0 : dpState.folders.length - 1;
          else curIdx = Math.max(0, Math.min(dpState.folders.length - 1, curIdx + (e.key === "ArrowDown" ? 1 : -1)));
          const next = dpState.folders[curIdx];
          if (next) {
            selectDirPickerRow(next.path);
            const rowEl = $("dp-list").children[curIdx];
            if (rowEl) rowEl.scrollIntoView({ block: "nearest" });
          }
        } else if (!inInput && e.key === "Enter" && dpState.selectedPath) {
          const active = document.activeElement;
          if (!active || (active.id !== "dp-select" && active.id !== "dp-cancel" && active.id !== "dp-btn-native")) {
            e.preventDefault();
            loadDirPickerPath(dpState.selectedPath);
          }
        }
        return;
      }

      if (modalOpen) return;

      if (!state.studioOpen) {
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f") {
          e.preventDefault();
          const searchEl = $("input-search");
          searchEl.focus();
          searchEl.select();
        }
        return;
      }

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        doSaveStudio();
      } else if (e.key === "PageUp") {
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
    initWindowResizing();
    initDropOverlay();
    const init = await api().get_initial_state();
    const cfg = init.config || {};
    state.platforms = init.platforms || [];
    state.enabledPlatforms = new Set(cfg.enabled_platforms || state.platforms.map((p) => p.id));
    state.upscaleEngine = init.upscale_engine || "4x";
    state.upscaleEngineZh = init.upscale_engine_zh || state.upscaleEngine;
    state.upscaleEngineEn = init.upscale_engine_en || state.upscaleEngine;
    state.scan = init.scan || state.scan;
    state.sortKey = cfg.sort_key || "sid";
    state.sortDir = cfg.sort_dir || "asc";

    setToggleVisual("tog-online-wrap", "chk-online-hd", cfg.use_online_hd !== false);
    setToggleVisual("tog-upscale-wrap", "chk-upscale-4x", cfg.use_upscale_4x !== false);
    applyTheme(cfg.theme || "light", false);
    updateMaximizeUi(!!init.maximized);
    syncSortHeaderUi();
    applyLang(cfg.lang || "zh", false);
    setMainBusy(init.busy);

    if (init.auto_open_studio) {
      openStudio(null, init.auto_open_studio);
    }
  }

  window.addEventListener("pywebviewready", boot);
})();
