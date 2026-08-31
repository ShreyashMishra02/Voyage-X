"use strict";

/*
 * ============================================================
 * VOYAGEX — SIGN UP / SIGN IN
 * ============================================================
 *
 * FastAPI endpoints:
 *
 * POST /api/auth/signup
 * POST /api/auth/signin
 *
 * Authentication is handled by FastAPI + Supabase.
 *
 * No frontend tokens.
 * No Bearer headers.
 * No protected routes.
 * ============================================================
 */

(function () {

    const thisScript = document.currentScript;

    const gateMode =
        thisScript?.getAttribute("data-mode") || "signup";


    // ========================================================
    // ELEMENTS
    // ========================================================

    const gateForm =
        document.getElementById("gateForm");

    const gateError =
        document.getElementById("gateError");

    const gateName =
        document.getElementById("gateName");

    const gateEmail =
        document.getElementById("gateEmail");

    const gatePw =
        document.getElementById("gatePw");

    const gatePwToggle =
        document.getElementById("gatePwToggle");

    const gateRemember =
        document.getElementById("gateRemember");

    const gateForgot =
        document.getElementById("gateForgot");

    const gateSubmit =
        document.getElementById("gateSubmit");

    const tabSignup =
        document.getElementById("tabSignup");

    const tabSignin =
        document.getElementById("tabSignin");


    // ========================================================
    // SAFETY
    // ========================================================

    if (!gateForm) {

        console.error(
            "VoyageX Auth: #gateForm was not found."
        );

        return;
    }


    // ========================================================
    // FASTAPI URL
    // ========================================================

    const API_BASE =
        (
            window.VOYAGEX_API_BASE ||
            "http://127.0.0.1:8000"
        ).replace(/\/$/, "");


    // ========================================================
    // ERROR
    // ========================================================

    function showError(message) {

        if (!gateError) return;

        gateError.textContent = message;

        gateError.classList.add("show");
    }


    function clearError() {

        if (!gateError) return;

        gateError.textContent = "";

        gateError.classList.remove("show");
    }


    // ========================================================
    // LOADING
    // ========================================================

    function setLoading(loading) {

        if (!gateSubmit) return;

        gateSubmit.disabled = loading;

        if (loading) {

            gateSubmit.dataset.originalText =
                gateSubmit.textContent;

            gateSubmit.textContent =
                gateMode === "signup"
                    ? "Creating account..."
                    : "Signing in...";

        } else {

            gateSubmit.textContent =
                gateSubmit.dataset.originalText ||
                (
                    gateMode === "signup"
                        ? "Create account"
                        : "Sign in"
                );
        }
    }


    // ========================================================
    // TAB NAVIGATION
    // ========================================================

    if (tabSignup) {

        tabSignup.addEventListener(
            "click",
            function () {

                if (gateMode !== "signup") {

                    window.location.href =
                        "signup.html";
                }
            }
        );
    }


    if (tabSignin) {

        tabSignin.addEventListener(
            "click",
            function () {

                if (gateMode !== "signin") {

                    window.location.href =
                        "signin.html";
                }
            }
        );
    }


    // ========================================================
    // PASSWORD SHOW / HIDE
    // ========================================================

    if (gatePwToggle && gatePw) {

        gatePwToggle.addEventListener(
            "click",
            function () {

                const show =
                    gatePw.type === "password";

                gatePw.type =
                    show ? "text" : "password";

                gatePwToggle.setAttribute(
                    "aria-label",
                    show
                        ? "Hide password"
                        : "Show password"
                );
            }
        );
    }


    // ========================================================
    // EMAIL VALIDATION
    // ========================================================

    function validEmail(email) {

        return /^[^\s@]+@[^\s@]+\.[^\s@]+$/
            .test(email);
    }


    // ========================================================
    // SIGN UP
    // ========================================================

    async function signup(
        name,
        email,
        password
    ) {

        let response;

        try {

            response = await fetch(
                API_BASE + "/api/auth/signup",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body: JSON.stringify({
                        name,
                        email,
                        password
                    })
                }
            );

        } catch (error) {

            console.error(
                "Signup connection error:",
                error
            );

            throw new Error(
                "Unable to connect to the FastAPI server. Make sure FastAPI is running on http://127.0.0.1:8000."
            );
        }


        let data = {};

        try {

            data = await response.json();

        } catch {

            throw new Error(
                "The server returned an invalid response."
            );
        }


        if (!response.ok) {

            let message =
                "Unable to create account.";

            if (data.detail) {

                if (Array.isArray(data.detail)) {

                    message =
                        data.detail
                            .map(
                                item =>
                                    item.msg ||
                                    "Invalid input."
                            )
                            .join(" ");

                } else {

                    message =
                        data.detail;
                }
            }

            throw new Error(message);
        }


        return data;
    }


    // ========================================================
    // SIGN IN
    // ========================================================

    async function signin(
        email,
        password
    ) {

        let response;

        try {

            response = await fetch(
                API_BASE + "/api/auth/signin",
                {
                    method: "POST",

                    headers: {
                        "Content-Type":
                            "application/json"
                    },

                    body: JSON.stringify({
                        email,
                        password
                    })
                }
            );

        } catch (error) {

            console.error(
                "Signin connection error:",
                error
            );

            throw new Error(
                "Unable to connect to the FastAPI server. Make sure FastAPI is running on http://127.0.0.1:8000."
            );
        }


        let data = {};

        try {

            data = await response.json();

        } catch {

            throw new Error(
                "The server returned an invalid response."
            );
        }


        if (!response.ok) {

            let message =
                "Unable to sign in.";

            if (data.detail) {

                if (Array.isArray(data.detail)) {

                    message =
                        data.detail
                            .map(
                                item =>
                                    item.msg ||
                                    "Invalid input."
                            )
                            .join(" ");

                } else {

                    message =
                        data.detail;
                }
            }

            throw new Error(message);
        }


        return data;
    }


    // ========================================================
    // FORM SUBMIT
    // ========================================================

    gateForm.addEventListener(
        "submit",
        async function (event) {

            event.preventDefault();

            clearError();


            const name =
                gateName
                    ? gateName.value.trim()
                    : "";

            const email =
                gateEmail
                    ? gateEmail.value.trim().toLowerCase()
                    : "";

            const password =
                gatePw
                    ? gatePw.value
                    : "";


            // ------------------------------------------------
            // VALIDATION
            // ------------------------------------------------

            if (
                gateMode === "signup" &&
                !name
            ) {

                showError(
                    "Enter your full name to continue."
                );

                gateName?.focus();

                return;
            }


            if (!email) {

                showError(
                    "Enter your email address."
                );

                gateEmail?.focus();

                return;
            }


            if (!validEmail(email)) {

                showError(
                    "That email address doesn't look right."
                );

                gateEmail?.focus();

                return;
            }


            if (!password) {

                showError(
                    "Enter your password."
                );

                gatePw?.focus();

                return;
            }


            if (password.length < 6) {

                showError(
                    "Password should be at least 6 characters."
                );

                gatePw?.focus();

                return;
            }


            setLoading(true);


            try {

                // =================================================
                // SIGN UP
                // =================================================

                if (gateMode === "signup") {

                    const result =
                        await signup(
                            name,
                            email,
                            password
                        );


                    console.log(
                        "VoyageX signup successful:",
                        result.user
                    );


                    try {

                        sessionStorage.setItem(
                            "voyagex_toast",
                            "Account created successfully. Please sign in."
                        );

                    } catch {}


                    window.location.href =
                        "signin.html";

                    return;
                }


                // =================================================
                // SIGN IN
                // =================================================

                const result =
                    await signin(
                        email,
                        password
                    );


                const user =
                    result.user || {};

                const userName =
                    user.name || email;


                console.log(
                    "VoyageX signin successful:",
                    user
                );


                /*
                 * IMPORTANT:
                 *
                 * We do NOT store:
                 *
                 * access_token
                 * refresh_token
                 * JWT
                 * Bearer token
                 *
                 * The frontend only remembers the user's
                 * display information for the current UI.
                 */

                try {

                    const remember =
                        gateRemember
                            ? gateRemember.checked
                            : false;

                    const storage =
                        remember
                            ? localStorage
                            : sessionStorage;

                    storage.setItem(
                        "voyagex_user_email",
                        user.email || email
                    );

                    storage.setItem(
                        "voyagex_user_name",
                        userName
                    );

                    /*
                     * Clear the other storage so the same
                     * information doesn't remain in both.
                     */

                    const otherStorage =
                        remember
                            ? sessionStorage
                            : localStorage;

                    otherStorage.removeItem(
                        "voyagex_user_email"
                    );

                    otherStorage.removeItem(
                        "voyagex_user_name"
                    );

                } catch {}


                try {

                    sessionStorage.setItem(
                        "voyagex_toast",
                        "Welcome back, " +
                        userName.split(" ")[0] +
                        "."
                    );

                } catch {}


                // ------------------------------------------------
                // RETURN TO EXISTING SITE
                // ------------------------------------------------

                if (
                    typeof window.vxNavigate ===
                    "function"
                ) {

                    window.vxNavigate(
                        "index.html"
                    );

                } else {

                    window.location.href =
                        "index.html";
                }


            } catch (error) {

                console.error(
                    "VoyageX authentication error:",
                    error
                );

                showError(
                    error.message ||
                    "Something went wrong. Please try again."
                );

            } finally {

                setLoading(false);
            }
        }
    );


    // ========================================================
    // FORGOT PASSWORD
    // ========================================================

    if (gateForgot) {

        gateForgot.addEventListener(
            "click",
            function (event) {

                event.preventDefault();

                if (
                    typeof window.toast ===
                    "function"
                ) {

                    window.toast(
                        "Password reset is not configured yet."
                    );

                } else {

                    alert(
                        "Password reset is not configured yet."
                    );
                }
            }
        );
    }

})();