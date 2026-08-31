"use strict";

/* ============================================================
   ROUTER
   ============================================================ */

const pageEls = {
    home: document.getElementById("page-home"),
};

function showPage(name) {
    Object.values(pageEls).forEach(function (el) {
        if (el) {
            el.classList.add("hidden");
        }
    });

    const page = pageEls[name] || pageEls.home;

    if (page) {
        page.classList.remove("hidden");
    }

    window.scrollTo({
        top: 0,
        behavior: "auto",
    });
}

function handleRoute() {
    const hash = location.hash || "#/home";

    showPage("home");

    setTimeout(function () {
        if (typeof initLeafletMap === "function") {
            initLeafletMap();
        }
    }, 60);

    if (!hash.startsWith("#/")) {
        const id = hash.slice(1);

        if (id) {
            setTimeout(function () {
                const el = document.getElementById(id);

                if (el) {
                    const behavior =
                        typeof reduceMotion !== "undefined" && reduceMotion
                            ? "auto"
                            : "smooth";

                    el.scrollIntoView({
                        behavior: behavior,
                    });
                }
            }, 80);
        }
    }
}

window.addEventListener("hashchange", handleRoute);

setTimeout(handleRoute, 0);