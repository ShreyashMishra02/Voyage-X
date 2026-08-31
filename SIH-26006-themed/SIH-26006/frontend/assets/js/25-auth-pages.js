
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
 * Frontend does NOT store:
 * - access tokens
 * - refresh tokens
 * - JWTs
 * - Bearer tokens
 *
 * The frontend only stores a simple login state and
 * display information for the UI.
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
    // EXTRACT API ERROR
    // ========================================================

    function getErrorMessage(
        data,
        fallback
    ) {

        if (!data || !data.detail) {
            return fallback;
        }

        if (Array.isArray(data.detail)) {

            return data.detail
                .map(function (item) {

                    return item.msg ||
                        "Invalid input.";

                })
                .join(" ");
        }

        return String(data.detail);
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
                        name: name,
                        email: email,
                        password: password
                    })
                }
            );

        } catch (error) {

            console.error(
                "Signup connection error:",
                error
            );

            throw new Error(
                "Unable to connect to the FastAPI server. " +
                "Make sure FastAPI is running on " +
                "http://127.0.0.1:8000."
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

            throw new Error(
                getErrorMessage(
                    data,
                    "Unable to create account."
                )
            );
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
                        email: email,
                        password: password
                    })
                }
            );

        } catch (error) {

            console.error(
                "Signin connection error:",
                error
            );

            throw new Error(
                "Unable to connect to the FastAPI server. " +
                "Make sure FastAPI is running on " +
                "http://127.0.0.1:8000."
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

            throw new Error(
                getErrorMessage(
                    data,
                    "Unable to sign in."
                )
            );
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


                    /*
                     * Signup does NOT automatically mark the user
                     * as logged in.
                     *
                     * User must sign in after creating account.
                     */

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


                // =================================================
                // IMPORTANT — LOGIN STATE
                // =================================================

                /*
                 * The main index.html navbar checks:
                 *
                 * localStorage.getItem("voyagex_logged_in")
                 *
                 * Therefore we set it to "true" only after
                 * FastAPI confirms a successful login.
                 */

                try {

                    localStorage.setItem(
                        "voyagex_logged_in",
                        "true"
                    );

                } catch (error) {

                    console.warn(
                        "Could not save login state:",
                        error
                    );
                }


                // =================================================
                // STORE DISPLAY INFORMATION
                // =================================================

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
                     * Remove the same information from the
                     * opposite storage.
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

                } catch (error) {

                    console.warn(
                        "Could not save user information:",
                        error
                    );
                }


                // =================================================
                // SUCCESS TOAST
                // =================================================

                try {

                    sessionStorage.setItem(
                        "voyagex_toast",
                        "Welcome back, " +
                        userName.split(" ")[0] +
                        "."
                    );

                } catch {}


                // =================================================
                // RETURN TO HOME
                // =================================================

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

})()
