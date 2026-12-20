(function () {
  "use strict";

  var schemeButtons = Array.prototype.slice.call(
    document.querySelectorAll("[data-scheme-target]")
  );
  var schemePanels = Array.prototype.slice.call(
    document.querySelectorAll("[data-scheme]")
  );

  function activateScheme(name) {
    if (!schemePanels.some(function (panel) {
      return panel.dataset.scheme === name;
    })) {
      return;
    }
    schemeButtons.forEach(function (button) {
      button.setAttribute(
        "aria-pressed",
        button.dataset.schemeTarget === name ? "true" : "false"
      );
    });
    schemePanels.forEach(function (panel) {
      panel.hidden = panel.dataset.scheme !== name;
    });
  }

  if (schemeButtons.length && schemePanels.length) {
    schemeButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        activateScheme(button.dataset.schemeTarget);
      });
    });
    var requestedScheme = window.location.hash.replace(/^#/, "");
    var initialScheme =
      requestedScheme === "classic" || requestedScheme === "contract"
        ? requestedScheme
        : "contract";
    activateScheme(initialScheme);
  }

  var filterButtons = Array.prototype.slice.call(
    document.querySelectorAll("[data-item-filter]")
  );
  var searchInput = document.getElementById("equipment-search");
  var equipmentGrid = document.getElementById("equipment-grid");
  var equipmentCount = document.getElementById("equipment-count");
  var equipmentEmpty = document.getElementById("equipment-empty");

  if (filterButtons.length && equipmentGrid) {
    var itemCards = Array.prototype.slice.call(
      equipmentGrid.querySelectorAll("[data-category]")
    );
    var activeCategory = "all";

    function applyEquipmentFilter() {
      var query = searchInput
        ? searchInput.value.trim().toLocaleLowerCase()
        : "";
      var visible = 0;
      itemCards.forEach(function (card) {
        var category = card.dataset.category || "";
        var haystack = (
          (card.dataset.search || "") + " " + card.textContent
        ).toLocaleLowerCase();
        var matchesCategory =
          activeCategory === "all" || category === activeCategory;
        var matchesQuery = !query || haystack.indexOf(query) !== -1;
        var show = matchesCategory && matchesQuery;
        card.classList.toggle("is-hidden", !show);
        if (show) {
          visible += 1;
        }
      });
      if (equipmentCount) {
        equipmentCount.textContent = visible + " / " + itemCards.length;
      }
      if (equipmentEmpty) {
        equipmentEmpty.hidden = visible !== 0;
      }
    }

    filterButtons.forEach(function (button) {
      button.addEventListener("click", function () {
        activeCategory = button.dataset.itemFilter || "all";
        filterButtons.forEach(function (other) {
          var active = other === button;
          other.classList.toggle("is-active", active);
          other.setAttribute("aria-pressed", active ? "true" : "false");
        });
        applyEquipmentFilter();
      });
    });
    if (searchInput) {
      searchInput.addEventListener("input", applyEquipmentFilter);
    }
    applyEquipmentFilter();
  }

  var copyButtons = Array.prototype.slice.call(
    document.querySelectorAll(".copy-button")
  );
  copyButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      var container = button.closest(".code-block");
      var code = container ? container.querySelector("code") : null;
      if (!code) {
        return;
      }
      var text = code.textContent || "";
      var write = navigator.clipboard && navigator.clipboard.writeText
        ? navigator.clipboard.writeText(text)
        : Promise.reject(new Error("clipboard unavailable"));
      write.then(function () {
        button.textContent = "已复制";
        window.setTimeout(function () {
          button.textContent = "复制";
        }, 1500);
      }).catch(function () {
        var range = document.createRange();
        range.selectNodeContents(code);
        var selection = window.getSelection();
        if (selection) {
          selection.removeAllRanges();
          selection.addRange(range);
        }
        button.textContent = "请按 Ctrl+C";
        window.setTimeout(function () {
          button.textContent = "复制";
        }, 1800);
      });
    });
  });
})();
