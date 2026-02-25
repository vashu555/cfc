const API_BASE_URL = ''+window.location.origin+''; // Real Backend
        let currentAuthRole = 'customer'; // 'customer' | 'introducer'
        let currentAuthMode = 'login';    // 'login' | 'signup'
        let currentIdentifier = '';
        let verifiedSignupEmail = '';
        let hubspotPrefill = null;
        let currentDashboardView = 'customer';
        let profileData = null;
        let profileRoleAction = null;
        let profileFetchPromise = null;
        let introducerLeadsCache = [];
        let activeLeadRemarksId = null;

        const rolesData = {
            introducer: { 
                title: "Introducer", 
                subtitle: "Referral Partner", 
                icon: "users", 
                color: "from-blue-500 to-indigo-600", 
                features: [
                    "Unique referral link generation", 
                    "Dashboard to track referred leads", 
                    "AUM generated tracking", 
                    "Commission & payout history", 
                    "Weekly/monthly auto-share wealth content"
                ] 
            },
            advisor: { 
                title: "Advisor", 
                subtitle: "Relationship Management", 
                icon: "briefcase", 
                color: "from-emerald-500 to-teal-600", 
                features: [
                    "AI-powered portfolio explanations", 
                    "Risk profiling & mismatch alerts", 
                    "Lead allocation & meeting scheduler", 
                    "Revenue & incentive visibility", 
                    "Compliance checklist & audit trail"
                ] 
            },
            customer: { 
                title: "Customer", 
                subtitle: "Investor Journey", 
                icon: "trending-up", 
                color: "from-amber-500 to-orange-600", 
                features: [
                    "Digital onboarding with Emirates ID", 
                    "Goal planning calculator", 
                    "Premium, uncluttered dashboard", 
                    "Investor Discipline Score tracking", 
                    "Market panic alerts with rational guidance"
                ] 
            },
            investor: { 
                title: "Investor", 
                subtitle: "Business Partner", 
                icon: "target", 
                color: "from-purple-500 to-violet-600", 
                features: [
                    "Company valuation updates", 
                    "Quarterly & annual reports access", 
                    "Board updates & AGM invitations", 
                    "Exit mechanism transparency", 
                    "Direct participation in CFC growth"
                ] 
            }
        };

        // --- INIT ---
        document.addEventListener('DOMContentLoaded', () => {
            renderEcosystemTabs('customer');
            lucide.createIcons();
            
            const user = JSON.parse(localStorage.getItem('cfc_user'));
            const urlParams = new URLSearchParams(window.location.search);
            const refCode = urlParams.get('ref');

            if (user) {
                // If they are already logged in, go straight to their dashboard
                const defaultDash = user.default_dashboard || user.role || 'customer';
                loadDashboard(defaultDash, user.id);
            } else if (refCode) {
                // Auto-route to Customer Signup if ?ref= is present in URL
                navigateTo('view-auth');
                setAuthRole('customer');
                setAuthMode('signup');
                
                // Pre-fill and lock the referral input field
                setReferralInput(refCode, true);
                
                // Show a welcome alert
                showAlert(`Referral code ${refCode} applied automatically!`, 'info');
            }
        });

        // --- UI UTILS ---
        function navigateTo(viewId) {
            const views = [
                'view-landing', 
                'view-auth', 
                'view-dash-customer', 
                'view-dash-introducer',
                'view-dash-superadmin'
            ];
            
            views.forEach(id => {
                document.getElementById(id).classList.add('hidden');
                document.getElementById(id).classList.remove('block');
            });
            
            document.getElementById(viewId).classList.remove('hidden');
            document.getElementById(viewId).classList.add('block');

            // Default auth entry should be simple login (no role selection).
            if (viewId === 'view-auth') {
                currentAuthMode = 'login';
                resetAuthForm();
            }

            window.scrollTo(0,0);
        }

        function toggleMobileMenu() {
            const menu = document.getElementById('mobile-menu');
            const icon = document.getElementById('menu-icon');
            if(menu.classList.contains('hidden')) {
                menu.classList.remove('hidden');
                icon.setAttribute('data-lucide', 'x');
            } else {
                menu.classList.add('hidden');
                icon.setAttribute('data-lucide', 'menu');
            }
            lucide.createIcons();
        }

        function renderEcosystemTabs(activeKey) {
            const tabsContainer = document.getElementById('ecosystem-tabs');
            const contentContainer = document.getElementById('ecosystem-content');
            
            tabsContainer.innerHTML = Object.entries(rolesData).map(([key, role]) => {
                const isActive = activeKey === key;
                const baseClasses = "flex items-center gap-3 px-6 py-3 rounded-2xl transition-all font-semibold";
                const activeClasses = isActive ? "bg-slate-900 text-white shadow-xl scale-105" : "bg-white text-slate-500 hover:bg-slate-100 shadow-sm";
                
                return `
                    <button onclick="renderEcosystemTabs('${key}')" class="${baseClasses} ${activeClasses}">
                        <i data-lucide="${role.icon}" class="w-5 h-5"></i>
                        <span>${role.title}</span>
                    </button>
                `;
            }).join('');

            const activeRole = rolesData[activeKey];
            
            const featuresHtml = activeRole.features.map(f => {
                return `
                    <li class="flex items-start gap-4 group">
                        <div class="mt-1 p-0.5 rounded-full bg-slate-100 text-slate-400 group-hover:bg-emerald-100 group-hover:text-emerald-600 transition-colors">
                            <i data-lucide="chevron-right" class="w-4 h-4"></i>
                        </div>
                        <span class="text-slate-700 font-medium text-lg">${f}</span>
                    </li>
                `;
            }).join('');

            contentContainer.innerHTML = `
                <div class="md:w-1/2 p-12 bg-gradient-to-br ${activeRole.color} text-white flex flex-col justify-center transition-colors duration-500">
                    <div class="bg-white/20 w-16 h-16 rounded-2xl flex items-center justify-center mb-6 backdrop-blur-md">
                        <i data-lucide="${activeRole.icon}" class="w-8 h-8"></i>
                    </div>
                    <h3 class="text-4xl font-bold mb-2">${activeRole.title} Interface</h3>
                    <p class="text-white/80 text-xl mb-8 font-medium">Role: ${activeRole.subtitle}</p>
                    <p class="text-white/70 leading-relaxed max-w-md">Access specialized tools tailored for your journey within the Client First Capital ecosystem.</p>
                </div>
                <div class="md:w-1/2 p-12 flex flex-col justify-center bg-white">
                    <h4 class="text-[10px] uppercase tracking-widest text-slate-400 font-bold mb-6">Key Capabilities</h4>
                    <ul class="space-y-6">
                        ${featuresHtml}
                    </ul>
                    <button onclick="setAuthRole('${activeKey === 'introducer' ? 'introducer' : 'customer'}'); navigateTo('view-auth');" class="mt-12 w-full md:w-max px-8 py-3 bg-slate-900 text-white rounded-xl font-bold hover:bg-slate-800 transition-colors shadow-lg shadow-slate-200">
                        Explore ${activeRole.title} Tools
                    </button>
                </div>
            `;
            lucide.createIcons();
        }

        // --- AUTH ---
        function showAlert(msg, type = 'error') {
            const alertBox = document.getElementById('auth-alert');
            const alertText = document.getElementById('auth-alert-text');
            const alertIcon = document.getElementById('auth-alert-icon');
            
            alertText.innerText = msg;
            
            if (type === 'error') {
                alertBox.className = "p-4 mb-6 rounded-xl text-sm font-semibold flex items-center gap-3 transition-all bg-red-100 text-red-700 border border-red-200 block animate-fade-in";
                alertIcon.setAttribute('data-lucide', 'alert-circle');
            } else {
                alertBox.className = "p-4 mb-6 rounded-xl text-sm font-semibold flex items-center gap-3 transition-all bg-blue-100 text-blue-700 border border-blue-200 block animate-fade-in";
                alertIcon.setAttribute('data-lucide', 'info');
            }
            
            lucide.createIcons();
        }

        function hideAlert() { 
            document.getElementById('auth-alert').classList.add('hidden'); 
        }

        function showToast(message, type = 'info', duration = 3000) {
            const container = document.getElementById('toast-container');
            const toast = document.createElement('div');
            const base = "px-4 py-3 rounded-xl text-sm font-semibold shadow-lg border backdrop-blur-sm";
            let styleClass = "bg-slate-900/95 text-white border-slate-800";
            if (type === 'success') {
                styleClass = "bg-emerald-600/95 text-white border-emerald-700";
            } else if (type === 'error') {
                styleClass = "bg-red-600/95 text-white border-red-700";
            } else if (type === 'warning') {
                styleClass = "bg-amber-500/95 text-white border-amber-600";
            }
            toast.className = `${base} ${styleClass} animate-fade-in`;
            toast.innerText = message;
            container.appendChild(toast);
            setTimeout(() => {
                toast.style.opacity = '0';
                toast.style.transform = 'translateX(12px)';
                toast.style.transition = 'opacity 180ms ease, transform 180ms ease';
                setTimeout(() => toast.remove(), 200);
            }, duration);
        }

        function getAuthHeaders() {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            const headers = {};
            if (user.token) {
                headers['Authorization'] = `Bearer ${user.token}`;
            }
            return headers;
        }

        function hideHubspotBanner() {
            document.getElementById('auth-hubspot-banner').classList.add('hidden');
        }

        function setReferralInput(value, locked) {
            const refInput = document.getElementById('auth-input-ref');
            refInput.value = value || '';
            if (locked) {
                refInput.setAttribute('readonly', 'true');
                refInput.classList.remove('bg-white');
                refInput.classList.add('bg-slate-100', 'text-slate-500', 'cursor-not-allowed', 'border-slate-300');
            } else {
                refInput.removeAttribute('readonly');
                refInput.classList.remove('bg-slate-100', 'text-slate-500', 'cursor-not-allowed', 'border-slate-300');
                refInput.classList.add('bg-white');
            }
        }

        function applyHubspotPrefill(prefill) {
            hubspotPrefill = prefill || null;
            if (prefill && prefill.found) {
                document.getElementById('auth-hubspot-banner').classList.remove('hidden');
                document.getElementById('auth-input-first-name').value = prefill.first_name || '';
                document.getElementById('auth-input-last-name').value = prefill.last_name || '';
                document.getElementById('auth-input-phone-number').value = prefill.phone_number || '';
                if (prefill.referral_code_used) {
                    setReferralInput(prefill.referral_code_used, true);
                }
            } else {
                hideHubspotBanner();
            }
        }

        function toggleAuthMode() { 
            if (currentAuthMode === 'login') {
                setAuthMode('signup');
            } else {
                setAuthMode('login');
            }
            hideAlert(); 
        }

        function setAuthMode(mode) {
            currentAuthMode = mode;
            const titleEl = document.getElementById('auth-form-title');
            const subtitleEl = document.getElementById('auth-form-subtitle');
            const modeTextEl = document.getElementById('auth-mode-text');
            const modeBtnEl = document.getElementById('auth-mode-btn');
            const roleToggle = document.getElementById('auth-role-toggle');
            
            if (mode === 'login') {
                titleEl.innerText = "Welcome Back";
                subtitleEl.innerText = "Enter your details to securely access your account.";
                modeTextEl.innerText = "Don't have an account? ";
                modeBtnEl.innerText = "Sign up";
                roleToggle.classList.add('hidden');
            } else {
                titleEl.innerText = "Create Account";
                subtitleEl.innerText = "Verify your email first, then complete your profile.";
                modeTextEl.innerText = "Already have an account? ";
                modeBtnEl.innerText = "Log in";
                roleToggle.classList.remove('hidden');
            }

            updateIdentifierInputMode();
        }

        function updateIdentifierInputMode() {
            const authLabelIdnt = document.getElementById('auth-label-idnt');
            const authInputIdnt = document.getElementById('auth-input-idnt');
            const authIconIdnt = document.getElementById('auth-icon-idnt');

            if (currentAuthMode === 'signup') {
                authLabelIdnt.innerText = "Email";
                authInputIdnt.placeholder = currentAuthRole === 'introducer' ? "partner@email.com" : "customer@email.com";
                authInputIdnt.type = "email";
                authIconIdnt.setAttribute('data-lucide', 'mail');
            } else {
                authLabelIdnt.innerText = "Email or Phone";
                authInputIdnt.placeholder = "Enter email or phone number";
                authInputIdnt.type = "text";
                authIconIdnt.setAttribute('data-lucide', 'mail');
            }

            const profileRefContainer = document.getElementById('auth-profile-ref-container');
            if (currentAuthMode === 'signup' && currentAuthRole === 'customer') {
                profileRefContainer.classList.remove('hidden');
            } else {
                profileRefContainer.classList.add('hidden');
            }
            lucide.createIcons();
        }

        function setAuthRole(role) {
            currentAuthRole = role;
            resetAuthForm();
            hideAlert();
            
            const customerTab = document.getElementById('tab-customer');
            const introducerTab = document.getElementById('tab-introducer');
            const authHeading = document.getElementById('auth-heading');
            
            const activeClass = "flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition-all bg-white text-slate-900 shadow-sm";
            const inactiveClass = "flex-1 flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition-all text-slate-500 hover:text-slate-700";
            
            if (role === 'customer') {
                customerTab.className = activeClass;
                introducerTab.className = inactiveClass;
                authHeading.innerText = "Your journey to disciplined wealth starts here.";
            } else {
                customerTab.className = inactiveClass;
                introducerTab.className = activeClass;
                authHeading.innerText = "Partner with us to build a wealthier community.";
            }
            updateIdentifierInputMode();
        }

        function resetAuthForm() {
            document.getElementById('form-identifier').classList.remove('hidden');
            document.getElementById('form-otp').classList.add('hidden');
            document.getElementById('form-profile').classList.add('hidden');
            document.getElementById('auth-mode-container').classList.remove('hidden');
            document.getElementById('auth-input-otp').value = '';
            document.getElementById('auth-input-first-name').value = '';
            document.getElementById('auth-input-last-name').value = '';
            document.getElementById('auth-input-phone-number').value = '';
            setReferralInput('', false);
            setAuthMode(currentAuthMode);
            currentIdentifier = '';
            verifiedSignupEmail = '';
            hubspotPrefill = null;
            hideHubspotBanner();
        }

        async function handleSendOtp(e) {
            e.preventDefault();
            const input = document.getElementById('auth-input-idnt').value.trim();
            if(!input) return;
            
            // --- Format Validation Logic ---
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            const phoneRegex = /^\+?[0-9\s\-()]{7,15}$/; 

            const isEmail = emailRegex.test(input);
            const isPhone = phoneRegex.test(input);

            if (currentAuthMode === 'signup') {
                if (!isEmail) {
                    showAlert("Signup requires a valid email address.", "error");
                    return;
                }
            } else {
                if (!isEmail && !isPhone) {
                    showAlert("Please enter a valid email address or phone number.", "error");
                    return;
                }
            }
            
            currentIdentifier = input;
            
            const btn = document.getElementById('btn-send-otp');
            btn.innerHTML = '<div class="w-6 h-6 border-2 border-transparent border-t-white rounded-full animate-spin"></div>';
            btn.disabled = true;
            hideAlert();

            try {
                const payload = { 
                    idnt: currentIdentifier, 
                    role: currentAuthRole, 
                    action: currentAuthMode 
                };

                const response = await fetch(`${API_BASE_URL}/auth/send-otp`, {
                    method: 'POST',
                    headers: { 
                        'Content-Type': 'application/json' 
                    },
                    body: JSON.stringify(payload)
                });

                if(!response.ok) {
                    const status = response.status;
                    const err = await response.json().catch(() => ({}));
                    const errMsg = (err.detail || err.message || "").toLowerCase();

                    // Logic: Tried to Sign Up, but already exists
                    if (currentAuthMode === 'signup' && (status === 409 || errMsg.includes('already') || errMsg.includes('exist'))) {
                        setAuthMode('login'); 
                        showAlert(`Looks like you're already registered as an ${currentAuthRole}! Please log in instead.`, "info");
                        return;
                    }
                    
                    // Logic: Tried to Log In, but does not exist
                    if (currentAuthMode === 'login' && (status === 404 || errMsg.includes('not found') || errMsg.includes('not registered'))) {
                        setAuthMode('signup');
                        showAlert("We couldn't find an account for those details. Let's get you signed up!", "info");
                        return;
                    }
                    
                    throw new Error(err.detail || err.message || "Failed to process request.");
                }
                const sendOtpData = await response.json().catch(() => ({}));

                // UI Transition on Success
                document.getElementById('form-identifier').classList.add('hidden');
                document.getElementById('auth-mode-container').classList.add('hidden');
                document.getElementById('form-otp').classList.remove('hidden');
                
                document.getElementById('auth-form-title').innerText = "Check your device";
                if (sendOtpData.channel === 'email') {
                    document.getElementById('auth-form-subtitle').innerText = `We sent a verification code to ${currentIdentifier} via email.`;
                } else {
                    document.getElementById('auth-form-subtitle').innerText = `OTP was generated for ${currentIdentifier}. Check backend console for phone OTP.`;
                }

            } catch (error) {
                if (error.message === 'Failed to fetch') {
                    showAlert('Cannot connect to backend server. Is it running?', "error");
                } else {
                    showAlert(error.message, "error");
                }
            } finally {
                btn.innerHTML = 'Send OTP';
                btn.disabled = false;
            }
        }

        async function handleVerify(e) {
            e.preventDefault();
            const otp = document.getElementById('auth-input-otp').value;
            
            const btn = document.getElementById('btn-verify');
            btn.innerHTML = '<div class="w-6 h-6 border-2 border-transparent border-t-white rounded-full animate-spin"></div>';
            btn.disabled = true;
            hideAlert();

            try {
                const payload = { 
                    idnt: currentIdentifier, 
                    otp: otp, 
                    role: currentAuthRole, 
                    action: currentAuthMode 
                };

                const response = await fetch(`${API_BASE_URL}/auth/verify`, {
                    method: 'POST',
                    headers: { 
                        'Content-Type': 'application/json' 
                    },
                    body: JSON.stringify(payload)
                });
                
                if(!response.ok) {
                    const err = await response.json().catch(() => ({}));
                    throw new Error(err.detail || err.message || "Incorrect OTP or network error.");
                }
                
                const responseData = await response.json();
                console.log("Backend Verify Response:", responseData);

                if (currentAuthMode === 'signup' && responseData.requires_profile) {
                    verifiedSignupEmail = responseData.verified_email || currentIdentifier;
                    document.getElementById('form-otp').classList.add('hidden');
                    document.getElementById('form-profile').classList.remove('hidden');
                    document.getElementById('auth-form-title').innerText = "Complete your profile";
                    document.getElementById('auth-form-subtitle').innerText = `Email verified for ${verifiedSignupEmail}. Fill details to finish signup.`;
                    applyHubspotPrefill(responseData.hubspot_prefill || null);
                    return;
                }
                
                // --- FIX: Add Fallbacks for Backend Response ---
                // If backend forgets to return role, use the one they selected. Ensure lowercase.
                const userRole = (responseData.role || currentAuthRole).toLowerCase(); 
                // If backend forgets to return ID, default to 1 to prevent immediate crashing
                const userId = responseData.id || responseData.user_id || 1; 
                
                const userToStore = {
                    ...responseData,
                    role: userRole,
                    id: userId
                };
                
                localStorage.setItem('cfc_user', JSON.stringify(userToStore));
                const defaultDash = userToStore.default_dashboard || userRole || 'customer';
                loadDashboard(defaultDash, userId);

            } catch (error) {
                if (error.message === 'Failed to fetch') {
                    showAlert('Cannot connect to backend server. Is it running?', "error");
                } else {
                    showAlert(`Verification Failed: ${error.message}`, "error");
                }
            } finally {
                btn.innerHTML = 'Verify & Secure Login';
                btn.disabled = false;
            }
        }

        async function handleCompleteSignup(e) {
            e.preventDefault();
            const firstName = document.getElementById('auth-input-first-name').value.trim();
            const lastName = document.getElementById('auth-input-last-name').value.trim();
            const phoneNumber = document.getElementById('auth-input-phone-number').value.trim();
            const refCode = document.getElementById('auth-input-ref').value.trim();

            if (!verifiedSignupEmail) {
                showAlert("Email verification expired. Please verify OTP again.", "error");
                resetAuthForm();
                return;
            }

            const phoneRegex = /^\+?[0-9\s\-()]{7,15}$/;
            if (!phoneRegex.test(phoneNumber)) {
                showAlert("Please enter a valid phone number.", "error");
                return;
            }

            const btn = document.getElementById('btn-complete-signup');
            btn.innerHTML = '<div class="w-6 h-6 border-2 border-transparent border-t-white rounded-full animate-spin"></div>';
            btn.disabled = true;
            hideAlert();

            try {
                const payload = {
                    email: verifiedSignupEmail,
                    role: currentAuthRole,
                    first_name: firstName,
                    last_name: lastName,
                    phone_number: phoneNumber,
                };

                if (currentAuthRole === 'customer' && refCode) {
                    payload.ref_code = refCode;
                }

                const response = await fetch(`${API_BASE_URL}/auth/complete-signup`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify(payload)
                });

                if (!response.ok) {
                    const err = await response.json().catch(() => ({}));
                    throw new Error(err.detail || err.message || "Failed to complete signup.");
                }

                const userData = await response.json();
                const userRole = (userData.role || currentAuthRole).toLowerCase();
                const userId = userData.id || userData.user_id;

                localStorage.setItem('cfc_user', JSON.stringify({
                    ...userData,
                    role: userRole,
                    id: userId
                }));

                const defaultDash = userData.default_dashboard || userRole || 'customer';
                loadDashboard(defaultDash, userId);
            } catch (error) {
                showAlert(`Signup Failed: ${error.message}`, "error");
            } finally {
                btn.innerHTML = 'Complete Signup';
                btn.disabled = false;
            }
        }

        async function fetchProfileData(forceRefresh = false) {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id || !user.token) {
                throw new Error("Please login again.");
            }

            if (!forceRefresh && profileData && profileData.id === user.id) {
                return profileData;
            }

            if (!forceRefresh && profileFetchPromise) {
                return profileFetchPromise;
            }

            profileFetchPromise = (async () => {
                const response = await fetch(`${API_BASE_URL}/auth/me/profile`, {
                    headers: getAuthHeaders()
                });
                const data = await response.json().catch(() => ({}));
                if (!response.ok) {
                    throw new Error(data.detail || data.message || "Failed to load profile.");
                }
                profileData = data;
                return data;
            })();

            try {
                return await profileFetchPromise;
            } finally {
                profileFetchPromise = null;
            }
        }

        function applyProfileToModal(data) {
            const firstName = data.hubspot?.first_name || data.local?.first_name || '--';
            const lastName = data.hubspot?.last_name || data.local?.last_name || '--';
            const phone = data.hubspot?.phone_number || data.local?.phone_number || '--';
            const email = data.email || '--';

            document.getElementById('profile-first-name').innerText = firstName;
            document.getElementById('profile-last-name').innerText = lastName;
            document.getElementById('profile-phone').innerText = phone;
            document.getElementById('profile-email').innerText = email;

            const roleTab = document.getElementById('profile-tab-role');
            const roleHelp = document.getElementById('profile-role-help');
            const roleBtn = document.getElementById('profile-role-action-btn');

            if (data.can_access_customer && data.can_access_introducer) {
                roleTab.classList.add('hidden');
                profileRoleAction = null;
            } else if (currentDashboardView === 'customer' && data.can_access_customer && !data.can_access_introducer) {
                roleTab.classList.remove('hidden');
                roleHelp.innerText = "Enable Introducer capability while keeping customer capability.";
                roleBtn.innerText = "Become Introducer";
                profileRoleAction = 'become_introducer';
            } else if (currentDashboardView === 'introducer' && data.can_access_introducer && !data.can_access_customer) {
                roleTab.classList.remove('hidden');
                roleHelp.innerText = "Enable Customer capability while keeping introducer capability.";
                roleBtn.innerText = "Become Customer";
                profileRoleAction = 'become_customer';
            } else {
                roleTab.classList.add('hidden');
                profileRoleAction = null;
            }

            document.getElementById('profile-default-toggle').checked = (data.default_dashboard === 'introducer');
            document.getElementById('profile-default-toggle').disabled = !data.can_access_introducer;

            const switchBtn = document.getElementById('profile-switch-btn');
            if (currentDashboardView === 'customer' && data.can_access_introducer) {
                switchBtn.innerText = "Switch to Introducer Dashboard";
                switchBtn.classList.remove('hidden');
            } else if (currentDashboardView === 'introducer' && data.can_access_customer) {
                switchBtn.innerText = "Switch to Customer Dashboard";
                switchBtn.classList.remove('hidden');
            } else {
                switchBtn.classList.add('hidden');
            }
        }

        // --- DASHBOARDS ---
        async function loadDashboard(role, userId) {
            currentDashboardView = role;
            // Prefetch profile in background so opening profile settings is instant.
            fetchProfileData().catch(err => console.error("Profile prefetch failed:", err.message));
            
            if (role === 'customer') {
                navigateTo('view-dash-customer');
                try {
                    const dashRes = await fetch(`${API_BASE_URL}/customer/me/dashboard`, {
                        headers: getAuthHeaders()
                    });
                    if(!dashRes.ok) {
                        throw new Error("Failed to fetch customer data");
                    }
                    const dashData = await dashRes.json();
                    
                    document.getElementById('cust-greeting').innerText = dashData.greeting || "Welcome";
                    document.getElementById('cust-aum').innerText = '₹' + (dashData.my_aum || 0).toLocaleString();
                    document.getElementById('cust-market-val').innerText = dashData.market_update?.nifty_50 || "--";
                    document.getElementById('cust-market-change').innerText = dashData.market_update?.status || "--";

                    const becomeBtn = document.getElementById('cust-become-intro-btn');
                    const becomeStatus = document.getElementById('cust-become-intro-status');
                    const switchIntroBtn = document.getElementById('cust-switch-intro-btn');
                    const custDefaultToggle = document.getElementById('cust-default-toggle');
                    if (dashData.can_become_introducer) {
                        becomeBtn.disabled = false;
                        becomeBtn.className = "bg-emerald-600 text-white px-4 py-2 rounded-lg text-sm font-semibold hover:bg-emerald-700 transition-colors";
                        becomeBtn.innerText = "Enable";
                        becomeStatus.classList.add('hidden');
                        becomeStatus.innerText = "";
                    } else {
                        becomeBtn.disabled = true;
                        becomeBtn.className = "bg-slate-300 text-slate-600 px-4 py-2 rounded-lg text-sm font-semibold cursor-not-allowed";
                        becomeBtn.innerText = "Enabled";
                        becomeStatus.classList.remove('hidden');
                        becomeStatus.innerText = "Already enabled.";
                    }

                    if (dashData.can_access_introducer) {
                        switchIntroBtn.classList.remove('hidden');
                        custDefaultToggle.disabled = false;
                        custDefaultToggle.checked = (dashData.default_dashboard === 'introducer');
                    } else {
                        switchIntroBtn.classList.add('hidden');
                        custDefaultToggle.checked = false;
                        custDefaultToggle.disabled = true;
                    }
                } catch (err) { 
                    console.error(err);
                    showToast(err.message || "Could not load customer dashboard.", "error");
                    return; 
                }

                document.getElementById('cust-education-list').innerHTML = `
                    <p class="text-sm text-emerald-600 animate-pulse col-span-2">Loading Academy content...</p>
                `;
                
                fetch(`${API_BASE_URL}/customer/education`)
                    .then(res => {
                        if(!res.ok) {
                            throw new Error("Failed to fetch education");
                        }
                        return res.json();
                    })
                    .then(eduData => {
                        const eduHtml = eduData.map(item => {
                            const iconName = item.type === 'Video' ? 'play-circle' : 'file-text';
                            return `
                                <div class="bg-white p-4 rounded-xl border border-slate-100 shadow-sm flex items-center justify-between hover:border-emerald-200 cursor-pointer transition-colors">
                                    <div class="flex items-center gap-3">
                                        <div class="bg-emerald-50 text-emerald-600 p-2 rounded-lg">
                                            <i data-lucide="${iconName}" class="w-5 h-5"></i>
                                        </div>
                                        <span class="font-semibold text-slate-800">${item.title}</span>
                                    </div>
                                    <span class="text-xs font-bold uppercase text-slate-400 tracking-wider">${item.type}</span>
                                </div>
                            `;
                        }).join('');
                        
                        document.getElementById('cust-education-list').innerHTML = eduHtml;
                        lucide.createIcons();
                    })
                    .catch(err => {
                        console.error("Education load error:", err);
                        document.getElementById('cust-education-list').innerHTML = `
                            <p class="text-sm text-red-500 col-span-2">Could not load Wealth Academy at this time.</p>
                        `;
                    });

            } 
            else if (role === 'introducer') {
                navigateTo('view-dash-introducer');
                try {
                    const [dashRes, contactsRes] = await Promise.all([
                        fetch(`${API_BASE_URL}/introducer/me/dashboard`, {
                            headers: getAuthHeaders()
                        }),
                        fetch(`${API_BASE_URL}/introducer/me/contacts`, {
                            headers: getAuthHeaders()
                        })
                    ]);
                    
                    if(!dashRes.ok || !contactsRes.ok) {
                        throw new Error("Failed to fetch introducer data");
                    }
                    
                    const dashData = await dashRes.json();
                    const contactsData = await contactsRes.json();
                    
                    document.getElementById('intro-ref-code').innerText = dashData.code;
                    document.getElementById('intro-stat-total').innerText = dashData.stats?.total_referred || 0;
                    document.getElementById('intro-stat-conv').innerText = dashData.stats?.total_converted || 0;
                    document.getElementById('intro-stat-rate').innerText = dashData.stats?.rate || "0%";
                    document.getElementById('intro-stat-earn').innerText = '₹' + (dashData.stats?.earnings || 0).toLocaleString();
                    const introDefaultToggle = document.getElementById('intro-default-toggle');
                    introDefaultToggle.checked = (dashData.default_dashboard === 'introducer');
                    introDefaultToggle.disabled = false;
                    
                    const leadsHtml = (contactsData.leads || []).map(lead => {
                        const statusClass = lead.status === 'converted' 
                            ? 'bg-emerald-100 text-emerald-700' 
                            : 'bg-amber-100 text-amber-700';
                        const remarksText = (lead.remarks || '').trim();
                        const remarksPreview = remarksText.length > 40 ? `${remarksText.slice(0, 40)}...` : remarksText;
                            
                        return `
                            <tr class="hover:bg-slate-50 transition-colors">
                                <td class="p-4 text-slate-700">${lead.first_name || ''} ${lead.last_name || ''}</td>
                                <td class="p-4 text-slate-600">${lead.email || '-'}</td>
                                <td class="p-4 text-slate-600">${lead.phone_number || '-'}</td>
                                <td class="p-4 text-slate-600">${remarksPreview || '-'}</td>
                                <td class="p-4">
                                    <span class="px-2 py-1 rounded text-xs font-bold uppercase tracking-wider ${statusClass}">
                                        ${lead.status}
                                    </span>
                                </td>
                                <td class="p-4 text-slate-500">${lead.date}</td>
                                <td class="p-4">
                                    <div class="flex items-center gap-2">
                                        <button onclick="openLeadRemarksModal(${lead.id})" class="bg-slate-100 hover:bg-slate-200 text-slate-700 px-3 py-1.5 rounded-lg text-xs font-semibold">
                                            Edit Remarks
                                        </button>
                                        <button onclick="deleteLead(${lead.id})" class="bg-red-100 hover:bg-red-200 text-red-700 px-3 py-1.5 rounded-lg text-xs font-semibold">
                                            Delete
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        `;
                    }).join('') || '<tr><td class="p-4 text-slate-500" colspan="7">No leads yet</td></tr>';
                    
                    const customersHtml = (contactsData.customers || []).map(customer => {
                        const statusClass = customer.status === 'converted'
                            ? 'bg-emerald-100 text-emerald-700'
                            : 'bg-amber-100 text-amber-700';

                        return `
                            <tr class="hover:bg-slate-50 transition-colors">
                                <td class="p-4 text-slate-700">${customer.first_name || ''} ${customer.last_name || ''}</td>
                                <td class="p-4 text-slate-600">${customer.email || '-'}</td>
                                <td class="p-4 text-slate-600">${customer.phone_number || '-'}</td>
                                <td class="p-4">
                                    <span class="px-2 py-1 rounded text-xs font-bold uppercase tracking-wider ${statusClass}">
                                        ${customer.status}
                                    </span>
                                </td>
                                <td class="p-4 text-slate-500">${customer.date}</td>
                            </tr>
                        `;
                    }).join('') || '<tr><td class="p-4 text-slate-500" colspan="5">No customers yet</td></tr>';

                    document.getElementById('intro-lead-list').innerHTML = leadsHtml;
                    document.getElementById('intro-customers-list').innerHTML = customersHtml;
                    introducerLeadsCache = contactsData.leads || [];
                    setIntroducerTab('customers');

                } catch (err) { 
                    console.error(err);
                    showToast(err.message || "Could not load introducer dashboard.", "error");
                }
            }
            else {
                showToast(`Unknown role '${role}' returned from backend.`, "error");
                navigateTo('view-landing');
            }
        }

        async function handleBecomeIntroducer() {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id || !user.token) {
                showToast("Please login again.", "error");
                return;
            }

            const btn = document.getElementById('cust-become-intro-btn');
            const statusText = document.getElementById('cust-become-intro-status');
            const originalBtnHtml = btn.innerHTML;
            btn.disabled = true;
            btn.innerHTML = '<span class="inline-flex items-center gap-2"><span class="w-3 h-3 border-2 border-white/40 border-t-white rounded-full animate-spin"></span>Enabling...</span>';
            statusText.classList.remove('hidden');
            statusText.innerText = "Enabling introducer capability...";

            try {
                const response = await fetch(`${API_BASE_URL}/customer/me/become-introducer`, {
                    method: 'POST',
                    headers: getAuthHeaders(),
                });
                const data = await response.json().catch(() => ({}));
                if (!response.ok) {
                    throw new Error(data.detail || data.message || "Failed to enable introducer mode.");
                }

                const updatedUser = {
                    ...user,
                    role: user.role || "customer",
                    is_introducer: true,
                    can_access_introducer: true,
                    default_dashboard: data.default_dashboard || user.default_dashboard || "customer",
                    referral_code: data.referral_code || user.referral_code,
                    token: data.token || user.token,
                };
                localStorage.setItem('cfc_user', JSON.stringify(updatedUser));
                try {
                    const refreshedProfile = await fetchProfileData(true);
                    if (!document.getElementById('profile-modal').classList.contains('hidden')) {
                        applyProfileToModal(refreshedProfile);
                        setProfileTab('personal');
                    }
                } catch (profileErr) {
                    console.error("Profile refresh after role update failed:", profileErr.message);
                }
                showToast(data.message || "Introducer mode enabled.", "success");
                loadDashboard("introducer", user.id);
            } catch (err) {
                showToast(err.message, "error");
                statusText.innerText = err.message;
                btn.disabled = false;
                btn.innerHTML = originalBtnHtml;
            }
        }

        async function openProfileSettings(fromDashboard) {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id || !user.token) {
                alert("Please login again.");
                return;
            }

            currentDashboardView = fromDashboard || currentDashboardView || 'customer';
            profileRoleAction = null;

            try {
                const data = await fetchProfileData(false);
                applyProfileToModal(data);
                document.getElementById('profile-modal').classList.remove('hidden');
                setProfileTab('personal');
                lucide.createIcons();

                // Refresh once in background to keep profile current.
                fetchProfileData(true).catch(() => {});
            } catch (err) {
                alert(err.message);
            }
        }

        function closeProfileSettings() {
            document.getElementById('profile-modal').classList.add('hidden');
        }

        function setProfileTab(tabName) {
            const tabs = ['personal', 'role', 'default'];
            tabs.forEach(tab => {
                const btn = document.getElementById(`profile-tab-${tab}`);
                const pane = document.getElementById(`profile-pane-${tab}`);
                if (tab === 'role' && !profileRoleAction) {
                    btn.classList.add('hidden');
                    pane.classList.add('hidden');
                    return;
                }
                if (tab === tabName) {
                    btn.className = "w-full text-left px-3 py-2 rounded-lg text-sm font-semibold bg-white text-slate-900 shadow-sm";
                    pane.classList.remove('hidden');
                } else {
                    btn.className = "w-full text-left px-3 py-2 rounded-lg text-sm font-semibold text-slate-600 hover:bg-white";
                    pane.classList.add('hidden');
                }
            });
        }

        async function handleRoleActionFromProfile() {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id || !user.token) {
                showToast("Please login again.", "error");
                return;
            }
            if (!profileRoleAction) {
                return;
            }

            const route = profileRoleAction === 'become_introducer'
                ? `${API_BASE_URL}/customer/me/become-introducer`
                : `${API_BASE_URL}/customer/me/become-customer`;
            const roleBtn = document.getElementById('profile-role-action-btn');
            const originalRoleBtnHtml = roleBtn.innerHTML;
            roleBtn.disabled = true;
            roleBtn.innerHTML = '<span class="inline-flex items-center gap-2"><span class="w-3 h-3 border-2 border-white/40 border-t-white rounded-full animate-spin"></span>Processing...</span>';
            showToast("Processing role update...", "info", 1500);

            try {
                const response = await fetch(route, {
                    method: 'POST',
                    headers: getAuthHeaders(),
                });
                const data = await response.json().catch(() => ({}));
                if (!response.ok) {
                    throw new Error(data.detail || data.message || "Role update failed.");
                }

                const updatedUser = {
                    ...user,
                    is_introducer: data.is_introducer ?? user.is_introducer,
                    is_customer: data.is_customer ?? user.is_customer,
                    default_dashboard: data.default_dashboard || user.default_dashboard || 'customer',
                    referral_code: data.referral_code || user.referral_code,
                    token: data.token || user.token,
                };
                localStorage.setItem('cfc_user', JSON.stringify(updatedUser));
                try {
                    const refreshedProfile = await fetchProfileData(true);
                    if (!document.getElementById('profile-modal').classList.contains('hidden')) {
                        applyProfileToModal(refreshedProfile);
                        setProfileTab('personal');
                    }
                } catch (profileErr) {
                    console.error("Profile refresh after role update failed:", profileErr.message);
                }
                showToast(data.message || "Role setting updated.", "success");
                closeProfileSettings();
                loadDashboard(currentDashboardView, user.id);
            } catch (err) {
                showToast(err.message, "error");
            } finally {
                roleBtn.disabled = false;
                roleBtn.innerHTML = originalRoleBtnHtml;
            }
        }

        function switchDashboard(target) {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id) {
                alert("Please login again.");
                return;
            }
            loadDashboard(target, user.id);
        }

        function switchDashboardFromProfile() {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id) {
                alert("Please login again.");
                return;
            }
            const target = currentDashboardView === 'customer' ? 'introducer' : 'customer';
            closeProfileSettings();
            loadDashboard(target, user.id);
        }

        async function setDefaultDashboard(target) {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id || !user.token) {
                showToast("Please login again.", "error");
                return;
            }

            try {
                const response = await fetch(`${API_BASE_URL}/customer/me/profile/set-default-dashboard?dashboard=${target}`, {
                    method: 'POST',
                    headers: getAuthHeaders(),
                });
                const data = await response.json().catch(() => ({}));
                if (!response.ok) {
                    throw new Error(data.detail || data.message || "Could not set default dashboard.");
                }

                const updatedUser = {
                    ...user,
                    default_dashboard: data.default_dashboard || target,
                    token: data.token || user.token,
                };
                localStorage.setItem('cfc_user', JSON.stringify(updatedUser));
                showToast(data.message || "Default dashboard updated.", "success");
            } catch (err) {
                showToast(err.message, "error");
            }
        }

        function handleDefaultToggle(isIntroducerDefault) {
            const target = isIntroducerDefault ? 'introducer' : 'customer';
            setDefaultDashboard(target);
        }

        function setIntroducerTab(tab) {
            const customersWrap = document.getElementById('intro-customers-wrap');
            const leadsWrap = document.getElementById('intro-leads-wrap');
            const customersTab = document.getElementById('intro-tab-customers');
            const leadsTab = document.getElementById('intro-tab-leads');

            if (tab === 'leads') {
                customersWrap.classList.add('hidden');
                leadsWrap.classList.remove('hidden');
                customersTab.className = "bg-slate-100 text-slate-700 px-4 py-2 rounded-lg text-sm font-semibold";
                leadsTab.className = "bg-slate-900 text-white px-4 py-2 rounded-lg text-sm font-semibold";
            } else {
                leadsWrap.classList.add('hidden');
                customersWrap.classList.remove('hidden');
                customersTab.className = "bg-slate-900 text-white px-4 py-2 rounded-lg text-sm font-semibold";
                leadsTab.className = "bg-slate-100 text-slate-700 px-4 py-2 rounded-lg text-sm font-semibold";
            }
        }

        function openAddLeadModal() {
            document.getElementById('add-lead-modal').classList.remove('hidden');
            lucide.createIcons();
        }

        function closeAddLeadModal() {
            document.getElementById('add-lead-modal').classList.add('hidden');
            document.getElementById('intro-add-lead-form').reset();
        }

        function openLeadRemarksModal(leadId) {
            const lead = introducerLeadsCache.find(item => Number(item.id) === Number(leadId));
            activeLeadRemarksId = leadId;
            document.getElementById('lead-remarks-edit').value = lead?.remarks || '';
            document.getElementById('lead-remarks-modal').classList.remove('hidden');
            lucide.createIcons();
        }

        function closeLeadRemarksModal() {
            activeLeadRemarksId = null;
            document.getElementById('lead-remarks-modal').classList.add('hidden');
        }

        async function saveLeadRemarks() {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id || !user.token) {
                showToast("Please login again.", "error");
                return;
            }
            if (!activeLeadRemarksId) {
                showToast("Lead not selected.", "error");
                return;
            }

            const remarks = document.getElementById('lead-remarks-edit').value.trim();
            const saveBtn = document.getElementById('lead-remarks-save-btn');
            const originalText = saveBtn.innerText;
            saveBtn.disabled = true;
            saveBtn.innerText = 'Saving...';

            try {
                const response = await fetch(`${API_BASE_URL}/introducer/me/leads/${activeLeadRemarksId}/remarks`, {
                    method: 'PATCH',
                    headers: {
                        ...getAuthHeaders(),
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ remarks }),
                });
                const data = await response.json().catch(() => ({}));
                if (!response.ok) {
                    throw new Error(data.detail || data.message || "Failed to update remarks.");
                }

                showToast(data.message || "Remarks updated.", "success");
                closeLeadRemarksModal();
                await loadDashboard('introducer', user.id);
                setIntroducerTab('leads');
            } catch (err) {
                showToast(err.message, "error");
            } finally {
                saveBtn.disabled = false;
                saveBtn.innerText = originalText;
            }
        }

        async function deleteLead(leadId) {
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id || !user.token) {
                showToast("Please login again.", "error");
                return;
            }

            const confirmed = confirm("Delete this lead? It will be removed from dashboard and marked BACKOUT in HubSpot.");
            if (!confirmed) return;

            try {
                const response = await fetch(`${API_BASE_URL}/introducer/me/leads/${leadId}`, {
                    method: 'DELETE',
                    headers: getAuthHeaders(),
                });
                const data = await response.json().catch(() => ({}));
                if (!response.ok) {
                    throw new Error(data.detail || data.message || "Failed to delete lead.");
                }

                showToast(data.message || "Lead deleted.", "success");
                await loadDashboard('introducer', user.id);
                setIntroducerTab('leads');
            } catch (err) {
                showToast(err.message, "error");
            }
        }

        async function handleAddLead(e) {
            e.preventDefault();
            const user = JSON.parse(localStorage.getItem('cfc_user') || '{}');
            if (!user.id || !user.token) {
                showToast("Please login again.", "error");
                return;
            }

            const payload = {
                first_name: document.getElementById('lead-first-name').value.trim(),
                last_name: document.getElementById('lead-last-name').value.trim(),
                email: document.getElementById('lead-email').value.trim(),
                phone_number: document.getElementById('lead-phone').value.trim(),
                remarks: document.getElementById('lead-remarks').value.trim(),
            };

            const btn = document.getElementById('lead-add-btn');
            btn.disabled = true;
            btn.innerText = 'Adding...';

            try {
                const response = await fetch(`${API_BASE_URL}/introducer/me/leads`, {
                    method: 'POST',
                    headers: {
                        ...getAuthHeaders(),
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(payload),
                });
                const data = await response.json().catch(() => ({}));
                if (!response.ok) {
                    throw new Error(data.detail || data.message || "Failed to add lead.");
                }

                showToast(data.message || "Lead added.", "success");
                closeAddLeadModal();
                await loadDashboard('introducer', user.id);
                setIntroducerTab('leads');
            } catch (err) {
                showToast(err.message, "error");
            } finally {
                btn.disabled = false;
                btn.innerText = 'Save Lead';
            }
        }

        // --- NEW COPY LINK FEATURE ---
        function copyReferralLink(event) {
            const code = document.getElementById('intro-ref-code').innerText;
            if (!code || code === '--') return;
            
            // Construct a shareable link using the current origin and adding ?ref=CODE
            const shareableLink = `${window.location.origin}?ref=${code}`;
            
            // Use an iframe-safe fallback method to copy text to clipboard
            const textArea = document.createElement("textarea");
            textArea.value = shareableLink;
            textArea.style.top = "0";
            textArea.style.left = "0";
            textArea.style.position = "fixed";
            
            document.body.appendChild(textArea);
            textArea.focus();
            textArea.select();

            try {
                document.execCommand('copy');
                showToast("Referral link copied!", "success");
                if (event?.currentTarget) {
                    const btn = event.currentTarget;
                    const originalHtml = btn.innerHTML;
                    btn.innerHTML = '<i data-lucide="check" class="w-3 h-3 text-emerald-600"></i><span class="text-emerald-700">Copied!</span>';
                    lucide.createIcons();
                    setTimeout(() => {
                        btn.innerHTML = originalHtml;
                        lucide.createIcons();
                    }, 2000);
                }
            } catch (err) {
                console.error('Fallback: Oops, unable to copy', err);
                showToast("Unable to copy referral link.", "error");
            }
            
            document.body.removeChild(textArea);
        }

        function handleLogout() {
            localStorage.removeItem('cfc_user');
            profileData = null;
            profileFetchPromise = null;
            profileRoleAction = null;
            navigateTo('view-landing');
            resetAuthForm();
        }

        // ==========================================
        // SUPERADMIN GOD-MODE LOGIC
        // ==========================================

        async function loadSuperAdmin() {
            navigateTo('view-dash-superadmin');
            document.getElementById('sa-loading').classList.remove('hidden');
            document.getElementById('sa-content').classList.add('hidden');

            try {
                const response = await fetch(`${API_BASE_URL}/superadmin/all-users`);
                if (!response.ok) {
                    throw new Error("Failed to fetch God View. Ensure backend allows /superadmin path.");
                }
                const data = await response.json();
                
                renderSuperAdminData(data);
                
                document.getElementById('sa-loading').classList.add('hidden');
                document.getElementById('sa-content').classList.remove('hidden');
                lucide.createIcons();
            } catch (err) {
                console.error(err);
                document.getElementById('sa-loading').innerHTML = `
                    <p class="text-red-400 font-bold mb-2">Connection Failed</p>
                    <p class="text-slate-500 text-sm">${err.message}</p>
                    <button onclick="navigateTo('view-landing')" class="mt-4 text-indigo-400 hover:text-indigo-300 underline text-sm">Return Home</button>
                `;
            }
        }

        function renderSuperAdminData(data) {
            const introsHtml = (data.introducers || []).map(user => {
                const rate = user.rate !== undefined ? user.rate : (user.current_rate || 0);
                const code = user.code || user.referral_code || 'N/A';
                
                return `
                    <tr class="hover:bg-slate-800/50 transition-colors group">
                        <td class="p-4 font-mono text-slate-300">#${user.id}</td>
                        <td class="p-4 text-slate-300">${user.identifier}</td>
                        <td class="p-4"><span class="bg-indigo-500/20 text-indigo-300 px-2 py-1 rounded font-mono text-xs">${code}</span></td>
                        <td class="p-4 text-emerald-400 font-bold">${rate}%</td>
                        <td class="p-4">
                            <button onclick="updateCommission(${user.id}, ${rate})" class="bg-slate-700 hover:bg-indigo-600 text-white px-3 py-1.5 rounded text-xs font-semibold transition-colors">
                                Edit Rate
                            </button>
                        </td>
                    </tr>
                `;
            }).join('') || '<tr><td colspan="5" class="p-4 text-center text-slate-500">No introducers found</td></tr>';

            const custsHtml = (data.customers || []).map(user => {
                const currentStatus = user.status || 'registered'; // Fallback if missing from backend
                const statusColor = currentStatus === 'converted' ? 'text-emerald-400 bg-emerald-500/20' : 'text-amber-400 bg-amber-500/20';
                
                let convertBtn = '';
                if (user.can_convert === true) {
                    convertBtn = `<button onclick="convertLead(${user.id})" class="bg-emerald-600 hover:bg-emerald-500 text-white px-3 py-1.5 rounded text-xs font-semibold transition-colors mr-2">Approve/Convert</button>`;
                } else {
                    convertBtn = `<button disabled class="bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700 px-3 py-1.5 rounded text-xs font-semibold mr-2">Already Converted</button>`;
                }

                return `
                    <tr class="hover:bg-slate-800/50 transition-colors group">
                        <td class="p-4 font-mono text-slate-300">#${user.id}</td>
                        <td class="p-4 text-slate-300">${user.identifier}</td>
                        <td class="p-4 text-white font-bold">₹${(user.aum || 0).toLocaleString()}</td>
                        <td class="p-4">
                            <span class="px-2 py-1 rounded text-[10px] font-bold uppercase tracking-widest ${statusColor}">
                                ${currentStatus}
                            </span>
                        </td>
                        <td class="p-4 flex items-center">
                            ${convertBtn}
                            <button onclick="updateAUM(${user.id}, ${user.aum || 0})" class="bg-slate-700 hover:bg-emerald-600 text-white px-3 py-1.5 rounded text-xs font-semibold transition-colors">
                                Edit AUM
                            </button>
                        </td>
                    </tr>
                `;
            }).join('') || '<tr><td colspan="5" class="p-4 text-center text-slate-500">No customers found</td></tr>';

            document.getElementById('sa-table-introducers').innerHTML = introsHtml;
            document.getElementById('sa-table-customers').innerHTML = custsHtml;
        }

        async function updateCommission(uid, currentRate) {
            const newRateStr = prompt(`Enter new commission rate (%) for Introducer #${uid}:`, currentRate);
            if (newRateStr === null || newRateStr.trim() === '') return;
            
            const newRate = parseFloat(newRateStr);
            if (isNaN(newRate)) return alert("Invalid rate number.");

            try {
                const response = await fetch(`${API_BASE_URL}/superadmin/set-user-commission/${uid}?rate=${newRate}`, {
                    method: 'POST'
                });
                if (!response.ok) throw new Error("Failed to update commission.");
                alert(`Successfully updated commission rate to ${newRate}%`);
                loadSuperAdmin(); // Refresh data
            } catch (err) {
                alert("Error: " + err.message);
            }
        }

        async function updateAUM(uid, currentAum) {
            const newAumStr = prompt(`Enter new AUM balance (₹) for Customer #${uid}:`, currentAum || 0);
            if (newAumStr === null || newAumStr.trim() === '') return;
            
            const newAum = parseFloat(newAumStr);
            if (isNaN(newAum)) return alert("Invalid AUM amount.");

            try {
                const response = await fetch(`${API_BASE_URL}/superadmin/update-customer-aum/${uid}?aum_value=${newAum}`, {
                    method: 'POST'
                });
                if (!response.ok) throw new Error("Failed to update AUM.");
                alert(`Successfully updated AUM to ₹${newAum.toLocaleString()}`);
                loadSuperAdmin(); // Refresh data
            } catch (err) {
                alert("Error: " + err.message);
            }
        }

        async function convertLead(uid) {
            if (!confirm(`Are you sure you want to officially convert Lead #${uid}? This will trigger commission calculations.`)) return;

            try {
                const response = await fetch(`${API_BASE_URL}/superadmin/convert-lead/${uid}`, {
                    method: 'POST'
                });
                if (!response.ok) throw new Error("Failed to convert lead.");
                alert(`Lead #${uid} successfully converted!`);
                loadSuperAdmin(); // Refresh data
            } catch (err) {
                alert("Error: " + err.message);
            }
        }
