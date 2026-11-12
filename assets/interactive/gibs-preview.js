/* =============================================================================
 * assets/interactive/gibs-preview.js
 * -----------------------------------------------------------------------------
 * NASA Global Imagery Browse Services (GIBS) satellite imagery preview module
 * for the India Drought Monitor (IDM).
 *
 * Provides an optional, non-destructive optical preview layer beneath the
 * interactive drought raster. Uses OGC WMS 1.1.1 in EPSG:4326 (matching IDM's
 * native Equirectangular canvas coordinate frame).
 *
 * Non-Negotiable Scientific Principles:
 * - NASA GIBS imagery is strictly an optical preview / visual reference.
 * - It does NOT provide quantitative drought index values or severity categories.
 * - Transparent source, layer, and observation date attribution is always displayed.
 * ========================================================================== */
(function () {
  "use strict";

  var GIBS_WMS_BASE = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi";

  var LAYERS = {
    modis_truecolor: {
      id: "MODIS_Terra_CorrectedReflectance_TrueColor",
      label: "MODIS True Color (Terra)",
      sensor: "Terra / MODIS",
      format: "image/jpeg",
      desc: "Natural-colour optical reflectance"
    },
    modis_bands721: {
      id: "MODIS_Terra_SurfaceReflectance_Bands721",
      label: "MODIS False Color (Bands 7-2-1)",
      sensor: "Terra / MODIS",
      format: "image/jpeg",
      desc: "SWIR-2 / NIR / Red (burn scars, soil moisture, vegetation stress)"
    },
    aqua_truecolor: {
      id: "MODIS_Aqua_CorrectedReflectance_TrueColor",
      label: "MODIS True Color (Aqua)",
      sensor: "Aqua / MODIS",
      format: "image/jpeg",
      desc: "Afternoon natural-colour optical reflectance"
    },
    viirs_truecolor: {
      id: "VIIRS_SNPP_CorrectedReflectance_TrueColor",
      label: "VIIRS True Color (Suomi NPP)",
      sensor: "Suomi NPP / VIIRS",
      format: "image/jpeg",
      desc: "High-resolution 375m true-colour imagery"
    }
  };

  /**
   * Constructs an OGC WMS 1.1.1 GetMap URL for NASA GIBS in EPSG:4326.
   * @param {string} layerId
   * @param {string} dateStr (YYYY-MM-DD)
   * @param {Array<number>} bbox [min_lon, min_lat, max_lon, max_lat]
   * @param {number} width
   * @param {number} height
   */
  function buildGetMapUrl(layerId, dateStr, bbox, width, height) {
    width = width || 840;
    height = height || 840;
    var b = [
      bbox[0].toFixed(4),
      bbox[1].toFixed(4),
      bbox[2].toFixed(4),
      bbox[3].toFixed(4)
    ].join(",");

    var params = [
      "SERVICE=WMS",
      "REQUEST=GetMap",
      "VERSION=1.1.1",
      "LAYERS=" + encodeURIComponent(layerId),
      "FORMAT=image/jpeg",
      "SRS=EPSG:4326",
      "BBOX=" + b,
      "WIDTH=" + width,
      "HEIGHT=" + height,
      "TIME=" + encodeURIComponent(dateStr)
    ];

    return GIBS_WMS_BASE + "?" + params.join("&");
  }

  /**
   * Mounts the NASA GIBS preview controls into an existing IDM map instance.
   * @param {Object} map IDM map instance returned by IDM.mountMap / buildMap
   * @param {Object} cfg Configuration element IDs and hooks
   */
  function mountPreview(map, cfg) {
    if (!map || !map.canvases || !map.canvases.raster) return null;
    cfg = cfg || {};

    var rasterCanvas = map.canvases.raster;
    var stage = rasterCanvas.parentElement; // .idm-canvas-stage

    // 1. Create or find the GIBS container layer in the canvas stage
    var gibsWrap = stage.querySelector(".idm-gibs-layer");
    if (!gibsWrap) {
      gibsWrap = document.createElement("div");
      gibsWrap.className = "idm-gibs-layer idm-hidden";
      gibsWrap.setAttribute("aria-hidden", "true");

      var img = document.createElement("img");
      img.className = "idm-gibs-img";
      img.alt = "NASA GIBS Satellite Preview Imagery";
      gibsWrap.appendChild(img);

      var status = document.createElement("div");
      status.className = "idm-gibs-status idm-hidden";
      gibsWrap.appendChild(status);

      // Insert before C_raster so satellite sits under the raster data layer
      stage.insertBefore(gibsWrap, rasterCanvas);
    }

    var gibsImg = gibsWrap.querySelector(".idm-gibs-img");
    var gibsStatus = gibsWrap.querySelector(".idm-gibs-status");

    // Internal state
    var active = false;
    var currentLayerKey = cfg.defaultLayer || "modis_truecolor";
    var currentOpacity = cfg.defaultOpacity != null ? cfg.defaultOpacity : 0.65;

    function getMapBBox() {
      var st = map.state;
      return [st.lat_W, st.long_S, st.lat_E, st.long_N];
    }

    function getTargetDate() {
      if (typeof cfg.getDate === "function") return cfg.getDate();
      if (cfg.dateSelect) {
        var ds = typeof cfg.dateSelect === "string" ? document.getElementById(cfg.dateSelect) : cfg.dateSelect;
        if (ds && ds.value) return ds.value;
      }
      return new Date().toISOString().slice(0, 10);
    }

    function updateImagery() {
      if (!active) return;
      var layerObj = LAYERS[currentLayerKey] || LAYERS.modis_truecolor;
      var bbox = getMapBBox();
      var dateStr = getTargetDate();

      gibsWrap.classList.remove("idm-hidden");
      if (gibsStatus) {
        gibsStatus.textContent = "Loading satellite preview…";
        gibsStatus.classList.remove("idm-hidden");
      }

      var url = buildGetMapUrl(layerObj.id, dateStr, bbox, 840, 840);
      gibsImg.onload = function () {
        if (gibsStatus) gibsStatus.classList.add("idm-hidden");
        updateBadge(layerObj, dateStr);
      };
      gibsImg.onerror = function () {
        if (gibsStatus) {
          gibsStatus.textContent = "Satellite imagery unavailable for " + dateStr;
          gibsStatus.classList.remove("idm-hidden");
        }
      };
      gibsImg.src = url;
    }

    function updateBadge(layerObj, dateStr) {
      if (cfg.badgeId) {
        var el = document.getElementById(cfg.badgeId);
        if (el) {
          el.innerHTML =
            "<span class='idm-gibs-badge-tag'>🛰️ Satellite Preview</span> " +
            "<strong>" + layerObj.label + "</strong> · " +
            dateStr + " · " +
            "<span class='idm-gibs-disclaimer'>Visual reference only (not a classified drought index)</span>";
          el.classList.remove("idm-hidden");
        }
      }
    }

    function hideBadge() {
      if (cfg.badgeId) {
        var el = document.getElementById(cfg.badgeId);
        if (el) el.classList.add("idm-hidden");
      }
    }

    function applyOpacity(val) {
      currentOpacity = Math.max(0, Math.min(1, val));
      if (gibsWrap) gibsWrap.style.opacity = String(currentOpacity);
      // When GIBS is active, ensure the drought raster blends gracefully
      if (active) {
        rasterCanvas.style.opacity = String(Math.max(0.4, 1.0 - currentOpacity * 0.45));
      } else {
        rasterCanvas.style.opacity = "1.0";
      }
    }

    function toggle(on) {
      active = (typeof on === "boolean") ? on : !active;
      if (active) {
        gibsWrap.classList.remove("idm-hidden");
        applyOpacity(currentOpacity);
        updateImagery();
      } else {
        gibsWrap.classList.add("idm-hidden");
        rasterCanvas.style.opacity = "1.0";
        hideBadge();
      }

      var btn = cfg.toggleBtnId ? document.getElementById(cfg.toggleBtnId) : null;
      if (btn) {
        if (active) {
          btn.classList.add("is-active");
          btn.setAttribute("aria-pressed", "true");
          btn.innerHTML = "<span aria-hidden='true'>🛰️</span> Preview: ON";
        } else {
          btn.classList.remove("is-active");
          btn.setAttribute("aria-pressed", "false");
          btn.innerHTML = "<span aria-hidden='true'>🛰️</span> Preview: OFF";
        }
      }

      var ctrls = cfg.controlsWrapId ? document.getElementById(cfg.controlsWrapId) : null;
      if (ctrls) {
        if (active) ctrls.classList.remove("idm-hidden");
        else ctrls.classList.add("idm-hidden");
      }
    }

    // Bind controls
    if (cfg.toggleBtnId) {
      var btnEl = document.getElementById(cfg.toggleBtnId);
      if (btnEl) btnEl.addEventListener("click", function () { toggle(); });
    }

    if (cfg.layerSelectId) {
      var selEl = document.getElementById(cfg.layerSelectId);
      if (selEl) {
        selEl.innerHTML = "";
        Object.keys(LAYERS).forEach(function (k) {
          var opt = document.createElement("option");
          opt.value = k;
          opt.textContent = LAYERS[k].label;
          if (k === currentLayerKey) opt.selected = true;
          selEl.appendChild(opt);
        });
        selEl.addEventListener("change", function () {
          currentLayerKey = selEl.value;
          updateImagery();
        });
      }
    }

    if (cfg.opacitySliderId) {
      var sliderEl = document.getElementById(cfg.opacitySliderId);
      if (sliderEl) {
        sliderEl.value = String(Math.round(currentOpacity * 100));
        sliderEl.addEventListener("input", function () {
          applyOpacity(parseFloat(sliderEl.value) / 100.0);
        });
      }
    }

    // Hook into map view changes (zoomToStateBoundingBox, resetZoom, mouseup zoom box)
    var origRenderStatic = map.renderStaticMap;
    if (typeof origRenderStatic === "function") {
      map.renderStaticMap = function () {
        origRenderStatic.apply(map, arguments);
        if (active) updateImagery();
      };
    }

    // Hook into date changes if date select element exists
    if (cfg.dateSelect) {
      var dEl = typeof cfg.dateSelect === "string" ? document.getElementById(cfg.dateSelect) : cfg.dateSelect;
      if (dEl) {
        dEl.addEventListener("change", function () {
          if (active) updateImagery();
        });
      }
    }

    // Initialize initial opacity
    applyOpacity(currentOpacity);

    return {
      toggle: toggle,
      updateImagery: updateImagery,
      setLayer: function (k) { if (LAYERS[k]) { currentLayerKey = k; updateImagery(); } },
      setOpacity: applyOpacity,
      isActive: function () { return active; }
    };
  }

  // Expose globally
  window.IDM_GIBS = {
    LAYERS: LAYERS,
    buildGetMapUrl: buildGetMapUrl,
    mountPreview: mountPreview
  };
})();
