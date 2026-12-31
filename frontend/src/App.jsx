
import { useEffect, useMemo, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";

import {
  loginUser,
  registerUser,
  logoutUser,
  getStoredUser,
  getRestaurants,
  getRestaurantMenu,
  getCart,
  addToCart,
  updateCartItem,
  removeCartItem,
  clearCart,
  getProfile,
  updateProfile,
  previewOrder,
  confirmOrder,
  getOrders,
  trackOrder,
  cancelOrder,
  chatWithAI,
} from "./services/api";

import {
  setupRecaptcha,
  sendPhoneOtp,
} from "./services/firebase";

import { loginWithPhone, loginWithGoogle } from "./services/api";

import "./App.css";

const DELIVERY_FEE = 30;

const ALLERGEN_OPTIONS = [
  "peanut",
  "milk",
  "soy",
  "gluten",
  "eggs",
  "shellfish",
  "fish",
  "tree nuts",
];

const AI_SUGGESTIONS = [
  {
    icon: "🍽️",
    label: "Recommend dishes for me",
    prompt: "Recommend five dishes available in my city based on my dietary preferences.",
  },
  {
    icon: "💰",
    label: "Optimize my food budget",
    prompt: "Find the maximum number of distinct dishes I can order from one restaurant within my default budget.",
  },
  {
    icon: "⭐",
    label: "Find highly rated dishes",
    prompt: "Suggest some highly rated dishes available in my city.",
  },
  {
    icon: "🥗",
    label: "Check my food preferences",
    prompt: "Recommend dishes that avoid my registered allergens and match my dietary preferences.",
  },
];

const getCuisineIcon = (cuisine = "") => {
  const value = cuisine.toLowerCase();

  if (value.includes("pizza") || value.includes("italian")) return "🍕";
  if (value.includes("burger") || value.includes("american")) return "🍔";
  if (value.includes("indian")) return "🍛";
  if (value.includes("chinese") || value.includes("asian")) return "🥡";
  if (value.includes("seafood")) return "🦐";
  if (value.includes("dessert") || value.includes("bakery")) return "🍰";
  if (value.includes("healthy") || value.includes("salad")) return "🥗";

  return "🍽️";
};

const getCuisineImage = (cuisine = "") => {
  const value = cuisine.toLowerCase();

  if (value.includes("pizza") || value.includes("italian")) {
    return "https://images.unsplash.com/photo-1579751626657-72bc17010498?w=700&auto=format&fit=crop";
  }

  if (value.includes("burger") || value.includes("american")) {
    return "https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=700&auto=format&fit=crop";
  }

  if (value.includes("indian")) {
    return "https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=700&auto=format&fit=crop";
  }

  if (value.includes("chinese") || value.includes("asian")) {
    return "https://images.unsplash.com/photo-1563245372-f21724e3856d?w=700&auto=format&fit=crop";
  }

  if (value.includes("seafood")) {
    return "https://images.unsplash.com/photo-1559737558-2f5a35f4523b?w=700&auto=format&fit=crop";
  }

  if (value.includes("dessert") || value.includes("bakery")) {
    return "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=700&auto=format&fit=crop";
  }

  return "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=700&auto=format&fit=crop";
};

const formatPrice = (amount) =>
  `\u20B9${Number(amount || 0).toFixed(2)}`;

function App() {
  // AUTHENTICATION
  const [user, setUser] = useState(() => getStoredUser());
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [registerFullName, setRegisterFullName] = useState("");
  const [registerCity, setRegisterCity] = useState("");
  const [authMode, setAuthMode] = useState("login");
  const [loginLoading, setLoginLoading] = useState(false);
  const [googleLoading, setGoogleLoading] = useState(false);
  const googleButtonRef = useRef(null);
  const googleLoginHandlerRef = useRef(null);

  // PHONE OTP LOGIN
  const [loginMethod, setLoginMethod] = useState("email");
  const [phoneNumber, setPhoneNumber] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [confirmationResult, setConfirmationResult] = useState(null);
  const [otpLoading, setOtpLoading] = useState(false);
  const recaptchaVerifierRef = useRef(null);

  // PROFILE AND ADDRESS
  const [profile, setProfile] = useState(null);
  const [deliveryAddress, setDeliveryAddress] = useState("");
  const [profileLoading, setProfileLoading] = useState(false);
  const [addressSaving, setAddressSaving] = useState(false);
  const [locationLoading, setLocationLoading] = useState(false);
  const [addressSuggestions, setAddressSuggestions] = useState([]);
  const [suggestionsLoading, setSuggestionsLoading] = useState(false);
  const [showAddressSuggestions, setShowAddressSuggestions] = useState(false);

  // PROFILE FORM
  const [profileForm, setProfileForm] = useState({
    city: "",
    address: "",
    diet: "veg",
    allergens: [],
    default_budget: 700,
  });

  const [profileSaving, setProfileSaving] = useState(false);

  // RESTAURANTS
  const [restaurants, setRestaurants] = useState([]);
  const [restaurantsLoading, setRestaurantsLoading] = useState(false);

  // MENU
  const [selectedRestaurant, setSelectedRestaurant] = useState(null);
  const [menu, setMenu] = useState([]);
  const [menuLoading, setMenuLoading] = useState(false);

  // CART
  const [cart, setCart] = useState(null);
  const [cartLoading, setCartLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  // ORDERS
  const [orders, setOrders] = useState([]);
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [placingOrder, setPlacingOrder] = useState(false);
  const [orderPreview, setOrderPreview] = useState(null);
  const [additionalConsent, setAdditionalConsent] = useState(false);
  const [lastOrder, setLastOrder] = useState(null);
  const [trackingInfo, setTrackingInfo] = useState(null);
  const [trackingOrderId, setTrackingOrderId] = useState(null);

  // INTERFACE
  const [activeTab, setActiveTab] = useState("restaurants");
  const activeTabRef = useRef("restaurants");
  const [search, setSearch] = useState("");
  const [cuisineFilter, setCuisineFilter] = useState("All");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  // AI ASSISTANT
  const [aiMessages, setAiMessages] = useState([]);
  const [aiInput, setAiInput] = useState("");
  const [aiLoading, setAiLoading] = useState(false);

  // VOICE ASSISTANT
  const recognitionRef = useRef(null);
  const welcomeAnnouncedRef = useRef(null);
  const handsFreeRef = useRef(false);
  const recognitionRestartRef = useRef(null);
  const speechPauseRef = useRef(false);
  const voiceRepliesRef = useRef(false);
  const voiceCheckoutStepRef = useRef("idle");
  const voiceCheckoutBusyRef = useRef(false);
  const voiceCheckoutCartSignatureRef = useRef("");
  const [isListening, setIsListening] = useState(false);
  const [isHandsFree, setIsHandsFree] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [voiceRepliesEnabled, setVoiceRepliesEnabled] = useState(false);
  const [voiceError, setVoiceError] = useState("");

  // LOAD PROFILE
  const loadProfile = async () => {
    setProfileLoading(true);

    try {
      const data = await getProfile();

      setProfile(data);
      setDeliveryAddress(data.address || "");

      setProfileForm({
        city: data.city || "",
        address: data.address || "",
        diet: data.diet || "veg",
        allergens: Array.isArray(data.allergens)
          ? data.allergens
          : [],
        default_budget: data.default_budget ?? 700,
      });

      setUser((previous) => {
        if (!previous) return previous;

        const updated = { ...previous, ...data };
        localStorage.setItem("user", JSON.stringify(updated));
        return updated;
      });
    } catch (err) {
      setError(err.message || "Unable to load your profile.");
    } finally {
      setProfileLoading(false);
    }
  };

  // SAVE COMPLETE PROFILE
  const handleSaveProfile = async (e) => {
    e.preventDefault();

    const city = profileForm.city.trim();
    const address = profileForm.address.trim();
    const budget = Number(profileForm.default_budget);

    if (!city) {
      setError("Please enter your city.");
      return;
    }

    if (!address) {
      setError("Please enter your delivery address.");
      return;
    }

    if (!Number.isFinite(budget) || budget <= 0) {
      setError("Please enter a valid food budget greater than zero.");
      return;
    }

    setProfileSaving(true);
    setError("");
    setNotice("");

    try {
      const updated = await updateProfile({
        city,
        address,
        diet: profileForm.diet,
        allergens: profileForm.allergens,
        default_budget: budget,
      });

      setProfile(updated);
      setDeliveryAddress(updated.address || "");

      setProfileForm({
        city: updated.city || "",
        address: updated.address || "",
        diet: updated.diet || "veg",
        allergens: Array.isArray(updated.allergens)
          ? updated.allergens
          : [],
        default_budget: updated.default_budget ?? 700,
      });

      setUser((previous) => {
        if (!previous) return previous;

        const next = { ...previous, ...updated };
        localStorage.setItem("user", JSON.stringify(next));
        return next;
      });

      setNotice("Profile updated successfully.");
    } catch (err) {
      setError(err.message || "Unable to update your profile.");
    } finally {
      setProfileSaving(false);
    }
  };

  // LOAD RESTAURANTS
  const loadRestaurants = async () => {
    setRestaurantsLoading(true);
    setError("");

    try {
      const data = await getRestaurants();
      setRestaurants(data.restaurants || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setRestaurantsLoading(false);
    }
  };

  // LOAD CART
  const loadCart = async () => {
    setCartLoading(true);

    try {
      const data = await getCart();
      setCart(data);
      return data;
    } catch (err) {
      if (
        (err.message || "").toLowerCase().includes("cart") ||
        (err.message || "").toLowerCase().includes("not found")
      ) {
        setCart(null);
      } else {
        setError(err.message);
      }
    } finally {
      setCartLoading(false);
    }
  };

  // LOAD ORDER HISTORY
  const loadOrders = async () => {
    setOrdersLoading(true);
    setError("");

    try {
      const data = await getOrders();
      setOrders(data.orders || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setOrdersLoading(false);
    }
  };

  // GOOGLE IDENTITY SERVICES
  useEffect(() => {
    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;

    if (user || !clientId) return;

    const scriptUrl = "https://accounts.google.com/gsi/client";

    const renderGoogleButton = () => {
      if (!window.google?.accounts?.id || !googleButtonRef.current) return;

      googleButtonRef.current.innerHTML = "";

      window.google.accounts.id.initialize({
        client_id: clientId,
        callback: (response) => {
          googleLoginHandlerRef.current?.(response);
        },
      });

      window.google.accounts.id.renderButton(googleButtonRef.current, {
        theme: "outline",
        size: "large",
        shape: "rectangular",
        text: "continue_with",
        width: 320,
      });
    };

    if (window.google?.accounts?.id) {
      renderGoogleButton();
      return;
    }

    let script = document.querySelector(`script[src="${scriptUrl}"]`);

    if (!script) {
      script = document.createElement("script");
      script.src = scriptUrl;
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    }

    script.addEventListener("load", renderGoogleButton);

    return () => {
      script.removeEventListener("load", renderGoogleButton);
    };
  }, [user]);

  // ADDRESS AUTOCOMPLETE USING PHOTON
  useEffect(() => {
    const query = deliveryAddress.trim();

    if (query.length < 3) { return; }

    const controller = new AbortController();

    const timer = setTimeout(async () => {
      try {
        setSuggestionsLoading(true);

        const params = new URLSearchParams({
          q: query,
          limit: "10",
          lang: "en",
        });

        const response = await fetch(
          `https://photon.komoot.io/api/?${params}`,
          { signal: controller.signal }
        );

        if (!response.ok) {
          throw new Error("Address search failed.");
        }

        const data = await response.json();

        const suggestions = (data.features || [])
          .filter((feature) => {
            const p = feature.properties || {};
            const countryCode = (p.countrycode || "").toUpperCase();
            const country = (p.country || "").toLowerCase();

            return (
              countryCode === "IN" ||
              country === "india" ||
              (!countryCode && !country)
            );
          })
          .map((feature) => {
            const p = feature.properties || {};

            const parts = [
              p.name,
              p.housenumber,
              p.building,
              p.street,
              p.neighbourhood,
              p.neighborhood,
              p.locality,
              p.suburb,
              p.residential,
              p.district,
              p.city || p.town || p.village || p.municipality,
              p.state,
              p.postcode,
              p.country,
            ];

            return {
              label: parts
                .filter(Boolean)
                .map((value) => String(value).trim())
                .filter(Boolean)
                .filter((value, index, values) =>
                  values.findIndex(
                    (item) => item.toLowerCase() === value.toLowerCase()
                  ) === index
                )
                .join(", "),
            };
          })
          .filter((item) => item.label)
          .slice(0, 5);

        setAddressSuggestions(suggestions);
        setShowAddressSuggestions(suggestions.length > 0);
      } catch (err) {
        if (err.name !== "AbortError") {
          console.error("Address autocomplete error:", err);
          setAddressSuggestions([]);
          setShowAddressSuggestions(false);
        }
      } finally {
        if (!controller.signal.aborted) {
          setSuggestionsLoading(false);
        }
      }
    }, 500);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [deliveryAddress]);

  // INITIAL DATA
  useEffect(() => {
    if (user) {
      loadRestaurants();
      loadCart();
      loadProfile();
    }
  }, [user?.id]);

  // AUTOMATIC ORDER STATUS REFRESH
  useEffect(() => {
    if (!user || activeTab !== "orders") return;

    let cancelled = false;

    const refreshOrders = async () => {
      try {
        const data = await getOrders();

        if (!cancelled) {
          setOrders(data.orders || []);
        }
      } catch (err) {
        if (!cancelled) {
          console.error("Automatic order refresh failed:", err);
        }
      }
    };

    refreshOrders();

    const intervalId = setInterval(refreshOrders, 10000);

    return () => {
      cancelled = true;
      clearInterval(intervalId);
    };
  }, [user?.id, activeTab]);

  // ESCAPE KEY STOPS VOICE OUTPUT
  useEffect(() => {
    const handleSpeechShortcut = (event) => {
      if (
        event.key === "Escape" &&
        "speechSynthesis" in window &&
        (window.speechSynthesis.speaking || window.speechSynthesis.pending)
      ) {
        event.preventDefault();
        window.speechSynthesis.cancel();
        setIsSpeaking(false);
      }
    };

    window.addEventListener("keydown", handleSpeechShortcut);

    return () => {
      window.removeEventListener("keydown", handleSpeechShortcut);
    };
  }, []);

  // CLEAN UP VOICE RESOURCES
  useEffect(() => {
    return () => {
      handsFreeRef.current = false;
      speechPauseRef.current = false;
      clearTimeout(recognitionRestartRef.current);

      const recognition = recognitionRef.current;
      recognitionRef.current = null;

      try {
        recognition?.stop();
      } catch {}

      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  // LOGIN
  const handleLogin = async (e) => {
    e.preventDefault();
    setError("");
    setLoginLoading(true);

    try {
      const data = await loginUser(email, password);
      setUser(data.user);
      setPassword("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoginLoading(false);
    }
  };

  // EMAIL/PASSWORD REGISTRATION
  const handleRegister = async (e) => {
    e.preventDefault();
    setError("");
    setNotice("");
    setLoginLoading(true);

    try {
      const data = await registerUser({
        full_name: registerFullName.trim(),
        email: email.trim(),
        password,
        city: registerCity.trim(),
      });

      setUser(data.user);
      setRegisterFullName("");
      setPassword("");
      setRegisterCity("");
    } catch (err) {
      setError(err.message || "Registration failed. Please try again.");
    } finally {
      setLoginLoading(false);
    }
  };
  // GOOGLE LOGIN
  const handleGoogleLogin = async (credentialResponse) => {
    const googleIdToken = credentialResponse?.credential;

    if (!googleIdToken) {
      setError("Google sign-in did not return a valid credential.");
      return;
    }

    setError("");
    setNotice("");
    setGoogleLoading(true);

    try {
      const data = await loginWithGoogle(googleIdToken);
      setUser(data.user);
      setPassword("");
    } catch (err) {
      setError(err.message || "Google login failed. Please try again.");
    } finally {
      setGoogleLoading(false);
    }
  };

  useEffect(() => {
    googleLoginHandlerRef.current = handleGoogleLogin;
  }, [handleGoogleLogin]);

  // SEND PHONE LOGIN OTP
  const handleSendPhoneOtp = async (e) => {
    e.preventDefault();

    const digits = phoneNumber.replace(/\D/g, "");

    if (!/^\d{10}$/.test(digits)) {
      setError("Please enter a valid 10-digit Indian mobile number.");
      return;
    }

    setError("");
    setOtpLoading(true);

    try {
      if (recaptchaVerifierRef.current) {
        recaptchaVerifierRef.current.clear();
        recaptchaVerifierRef.current = null;
      }

      const verifier = setupRecaptcha("phone-recaptcha");
      recaptchaVerifierRef.current = verifier;

      const result = await sendPhoneOtp(`+91${digits}`, verifier);

      setConfirmationResult(result);
      setNotice("OTP sent successfully. Please check your phone.");
    } catch (err) {
      recaptchaVerifierRef.current?.clear();
      recaptchaVerifierRef.current = null;
      setError(err.message || "Unable to send OTP. Please try again.");
    } finally {
      setOtpLoading(false);
    }
  };

  // VERIFY PHONE LOGIN OTP
  const handleVerifyPhoneOtp = async (e) => {
    e.preventDefault();

    if (!confirmationResult) {
      setError("Please request an OTP first.");
      return;
    }

    if (!/^\d{6}$/.test(otpCode.trim())) {
      setError("Please enter the 6-digit OTP.");
      return;
    }

    setError("");
    setOtpLoading(true);

    try {
      const credential = await confirmationResult.confirm(otpCode.trim());
      const firebaseIdToken = await credential.user.getIdToken();

      const data = await loginWithPhone(firebaseIdToken);

      setUser(data.user);
      setPhoneNumber("");
      setOtpCode("");
      setConfirmationResult(null);
      recaptchaVerifierRef.current?.clear();
      recaptchaVerifierRef.current = null;
      setNotice("");
    } catch (err) {
      setError(err.message || "OTP verification failed. Please try again.");
    } finally {
      setOtpLoading(false);
    }
  };

  // VOICE INPUT
  const startVoiceInput = (continuous = false) => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      if (continuous) {
        handsFreeRef.current = false;
        setIsHandsFree(false);
        clearTimeout(recognitionRestartRef.current);
      }

      setVoiceError("Voice input is not supported by this browser.");
      return;
    }

    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
      recognitionRef.current = null;
    }

    clearTimeout(recognitionRestartRef.current);
    setVoiceError("");

    const recognition = new SpeechRecognition();
    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.continuous = continuous;
    recognition.maxAlternatives = 3;

    recognition.onstart = () => {
      setIsListening(true);
      setVoiceError("");
    };

    recognition.onresult = (event) => {
      const result = event.results[event.results.length - 1];
      const alternatives = Array.from(result || []).map(
        (item) => item.transcript?.trim()
      ).filter(Boolean);

      let transcript = alternatives[0] || "";

      const isCartCommand = /\\b(show|view|display|open|check|see)\\s+(my\\s+)?(cart|card)\\b/i.test(transcript);

      if (isCartCommand) {
        const cartAlternative = alternatives.find((text) =>
          /\\b(show|view|display|open|check|see)\\s+(my\\s+)?cart\\b/i.test(text)
        );

        if (cartAlternative) {
          transcript = cartAlternative;
        } else {
          transcript = transcript.replace(/\\bcard\\b/gi, "cart");
        }
      }

      if (transcript) {
        handleSendAIMessage(null, transcript);
      }
    };

    recognition.onerror = (event) => {
      const messages = {
        "not-allowed": "Microphone permission denied. Please allow microphone access.",
        "no-speech": "No speech detected. Listening will resume.",
        "audio-capture": "No microphone was detected.",
        "network": "Voice recognition encountered a network error.",
        "aborted": "Voice recognition stopped.",
      };

      if (event.error !== "no-speech" && event.error !== "aborted") {
        setVoiceError(messages[event.error] || "Voice recognition failed.");
      }

      if (["not-allowed", "service-not-allowed", "audio-capture", "network"].includes(event.error)) {
        handsFreeRef.current = false;
        setIsHandsFree(false);
        clearTimeout(recognitionRestartRef.current);
      }
    };

    recognition.onend = () => {
      if (recognitionRef.current === recognition) {
        recognitionRef.current = null;
      }

      setIsListening(false);

      if (handsFreeRef.current && !speechPauseRef.current) {
        clearTimeout(recognitionRestartRef.current);

        recognitionRestartRef.current = setTimeout(() => {
          if (
            handsFreeRef.current &&
            !speechPauseRef.current &&
            !recognitionRef.current
          ) {
            startVoiceInput(true);
          }
        }, 700);
      }
    };

    recognitionRef.current = recognition;

    try {
      recognition.start();
    } catch {
      recognitionRef.current = null;
      setIsListening(false);

      if (continuous) {
        handsFreeRef.current = false;
        setIsHandsFree(false);
        clearTimeout(recognitionRestartRef.current);
      }

      setVoiceError("Could not start the microphone. Please try again.");
    }
  };

  const stopVoiceInput = () => {
    handsFreeRef.current = false;
    setIsHandsFree(false);
    speechPauseRef.current = true;
    clearTimeout(recognitionRestartRef.current);

    const recognition = recognitionRef.current;
    recognitionRef.current = null;

    try {
      recognition?.stop();
    } catch {}

    setIsListening(false);
  };

  // VOICE OUTPUT
  const stopSpeaking = () => {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }

    setIsSpeaking(false);
    speechPauseRef.current = false;

    if (handsFreeRef.current) {
      clearTimeout(recognitionRestartRef.current);

      recognitionRestartRef.current = setTimeout(() => {
        if (handsFreeRef.current && !recognitionRef.current) {
          startVoiceInput(true);
        }
      }, 500);
    }
  };

  const speakAssistantResponse = (message) => {
    if (
      activeTabRef.current !== "ai" ||
      !voiceRepliesRef.current ||
      !("speechSynthesis" in window) ||
      !message
    ) {
      return;
    }

    speechPauseRef.current = true;
    clearTimeout(recognitionRestartRef.current);

    const recognition = recognitionRef.current;
    recognitionRef.current = null;

    try {
      recognition?.stop();
    } catch {}

    setIsListening(false);
    window.speechSynthesis.cancel();

    const spokenMessage = message
      .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
      .replace(/^\s{0,3}#{1,6}\s+/gm, "")
      .replace(/^\s*[-*+]\s+/gm, "")
      .replace(/^\s*\d+[.)]\s+/gm, "")
      .replace(/\*\*(.*?)\*\*/g, "$1")
      .replace(/__(.*?)__/g, "$1")
      .replace(/[*_`~]/g, "")
      .replace(/<[^>]*>/g, "")
      .replace(/\s+/g, " ")
      .trim();

    const numberToIndianWords = (value) => {
      const ones = [
        "zero", "one", "two", "three", "four", "five",
        "six", "seven", "eight", "nine", "ten", "eleven",
        "twelve", "thirteen", "fourteen", "fifteen",
        "sixteen", "seventeen", "eighteen", "nineteen"
      ];

      const tens = [
        "", "", "twenty", "thirty", "forty",
        "fifty", "sixty", "seventy", "eighty", "ninety"
      ];

      const convert = (num) => {
        if (num < 20) return ones[num];

        if (num < 100) {
          return tens[Math.floor(num / 10)] +
            (num % 10 ? " " + ones[num % 10] : "");
        }

        const scales = [
          [10000000, "crore"],
          [100000, "lakh"],
          [1000, "thousand"],
          [100, "hundred"]
        ];

        for (const [scale, label] of scales) {
          if (num >= scale) {
            return convert(Math.floor(num / scale)) +
              " " + label +
              (num % scale ? " " + convert(num % scale) : "");
          }
        }

        return "";
      };

      return convert(value);
    };

    const spokenCurrencyMessage = spokenMessage.replace(
      /(?:\u20B9|Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)/gi,
      (_, amount) => {
        const numericAmount = Number(amount.replace(/,/g, ""));
        if (!Number.isFinite(numericAmount)) return amount;

        const rupees = Math.floor(numericAmount);
        const paise = Math.round((numericAmount - rupees) * 100);

        return numberToIndianWords(rupees) + " rupees" +
          (paise ? " and " + numberToIndianWords(paise) + " paise" : "");
      }
    );

    const utterance = new window.SpeechSynthesisUtterance(spokenCurrencyMessage);
    utterance.lang = "en-IN";

    const heeraVoice = window.speechSynthesis
      .getVoices()
      .find(
        (voice) =>
          voice.name.includes("Microsoft Heera") &&
          voice.lang === "en-IN"
      );

    if (heeraVoice) {
      utterance.voice = heeraVoice;
    }

    utterance.rate = 0.9;
    utterance.pitch = 1;

    const finishSpeaking = () => {
      setIsSpeaking(false);
      speechPauseRef.current = false;

      if (handsFreeRef.current) {
        clearTimeout(recognitionRestartRef.current);

        recognitionRestartRef.current = setTimeout(() => {
          if (
            handsFreeRef.current &&
            !speechPauseRef.current &&
            !recognitionRef.current
          ) {
            startVoiceInput(true);
          }
        }, 500);
      }
    };

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = finishSpeaking;
    utterance.onerror = finishSpeaking;

    window.speechSynthesis.speak(utterance);
  };

  const toggleHandsFree = () => {
    if (handsFreeRef.current) {
      stopVoiceInput();
      return;
    }

    handsFreeRef.current = true;
    speechPauseRef.current = false;
    clearTimeout(recognitionRestartRef.current);
    setIsHandsFree(true);
    voiceRepliesRef.current = true;
    setVoiceRepliesEnabled(true);
    setVoiceError("");
    startVoiceInput(true);
  };

  const toggleVoiceReplies = () => {
    if (voiceRepliesRef.current) {
      voiceRepliesRef.current = false;
      stopSpeaking();
      setVoiceRepliesEnabled(false);
    } else {
      voiceRepliesRef.current = true;
      setVoiceRepliesEnabled(true);
      setVoiceError("");
    }
  };

  // VOICE CHECKOUT HELPERS
  const getVoiceCartSignature = (currentCart) =>
    JSON.stringify(
      (currentCart?.items || [])
        .map((item) => ({
          dish_id: item.dish_id,
          quantity: item.quantity,
          price: item.price,
        }))
        .sort((a, b) => a.dish_id - b.dish_id)
    );

  const formatVoicePrice = (amount) =>
    new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 2,
    }).format(Number(amount) || 0);

  const isExplicitVoiceYes = (message) =>
    /^(yes|yes please|yeah|yeah please|yep|yup|correct|confirm|confirm order|place order|go ahead|do it|sure|proceed)$/i.test(
      message.trim().replace(/[.!?]+$/, "")
    );

  const isExplicitVoiceNo = (message) =>
    /^(no|no thanks|no thank you|nope|don't|do not|cancel|cancel order|not now|stop)$/i.test(
      message.trim().replace(/[.!?]+$/, "")
    );

  const sendVoiceAssistantMessage = (message) => {
    setAiMessages((previous) => [
      ...previous,
      { role: "assistant", content: message },
    ]);

    speakAssistantResponse(message);
  };

  // WELCOME ANNOUNCEMENT
  const speakWelcomeMessage = () => {
    if (!("speechSynthesis" in window)) {
      setVoiceError("Speech output is not supported by this browser.");
      return;
    }

    window.speechSynthesis.cancel();

    const currentUser = user?.id || user?.email;
    if (currentUser) {
      welcomeAnnouncedRef.current = currentUser;
    }

    const utterance = new window.SpeechSynthesisUtterance(
      "Welcome to Twiggy Genie. What would you like to order? " +
      "For the easiest voice ordering experience, press Tab until you hear Hands-free Off, then press Enter or Space to activate it. " +
      "Allow microphone permission when your browser asks. " +
      "Hands-free mode will listen continuously until you turn it off. " +
      "You can say things like, add two vegetable burgers and one pizza. " +
      "Twiggy will read your cart items, quantities, prices, delivery fee and total aloud. " +
      "Twiggy will then ask whether you want to change your delivery address. " +
      "Before an order is placed, Twiggy will ask for your final confirmation. " +
      "Only say yes when you really want to place the order. " +
      "Say no if you do not want to place it. " +
      "Use Tab to move between controls and Enter or Space to activate a button. " +
      "You can also use the regular microphone button for one voice request, or type a message and press Send. " +
      "Turn hands-free mode off whenever you want to stop listening."
    );

    utterance.lang = "en-IN";

    const heeraVoice = window.speechSynthesis
      .getVoices()
      .find(
        (voice) =>
          voice.name.includes("Microsoft Heera") &&
          voice.lang === "en-IN"
      );

    if (heeraVoice) {
      utterance.voice = heeraVoice;
    }

    utterance.rate = 0.9;
    utterance.pitch = 1;

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);

    window.speechSynthesis.speak(utterance);
  };

  // STOP SPEECH WHEN NAVIGATING BETWEEN TABS
  useEffect(() => {
    activeTabRef.current = activeTab;
    stopSpeaking();
  }, [activeTab]);

  // VOICE CHECKOUT CONVERSATION
  const handleVoiceCheckoutMessage = async (message) => {
    const step = voiceCheckoutStepRef.current;

    if (step === "idle") return false;

    if (voiceCheckoutBusyRef.current) return true;

    voiceCheckoutBusyRef.current = true;

    setAiMessages((previous) => [
      ...previous,
      { role: "user", content: message },
    ]);

    const normalized = message.trim().replace(/[.!?]+$/, "");

    try {
      if (step === "awaiting_address_change") {
        if (isExplicitVoiceYes(normalized)) {
          voiceCheckoutStepRef.current = "awaiting_new_address";
          sendVoiceAssistantMessage(
            "Please speak your complete new delivery address, including house number, street, area, and city."
          );
        } else if (isExplicitVoiceNo(normalized)) {
          voiceCheckoutStepRef.current = "awaiting_order_confirmation";
          sendVoiceAssistantMessage(
            "Your saved delivery address will remain unchanged. Should I place your order? Please say yes to confirm or no to cancel."
          );
        } else {
          sendVoiceAssistantMessage(
            "I didn't catch that. Would you like to change your delivery address? Please say yes or no."
          );
        }

        return true;
      }

      if (step === "awaiting_new_address") {
        if (
          normalized.length < 8 ||
          isExplicitVoiceYes(normalized) ||
          isExplicitVoiceNo(normalized)
        ) {
          sendVoiceAssistantMessage(
            "That address seems incomplete. Please speak your full delivery address."
          );
          return true;
        }

        const savedProfile = await updateProfile({
          address: normalized,
        });

        setProfile(savedProfile);
        setDeliveryAddress(savedProfile.address || normalized);

        const updatedUser = { ...user, ...savedProfile };
        setUser(updatedUser);
        localStorage.setItem("user", JSON.stringify(updatedUser));

        setProfileForm((previous) => ({
          ...previous,
          address: savedProfile.address || normalized,
        }));

        voiceCheckoutStepRef.current = "awaiting_order_confirmation";

        sendVoiceAssistantMessage(
          `Your delivery address has been updated to ${savedProfile.address || normalized}. Should I place your order? Please say yes to confirm or no to cancel.`
        );

        return true;
      }

      if (step === "awaiting_order_confirmation") {
        if (isExplicitVoiceNo(normalized)) {
          voiceCheckoutStepRef.current = "idle";
          voiceCheckoutCartSignatureRef.current = "";
          sendVoiceAssistantMessage(
            "No problem. Your order has not been placed. Your items are still in your cart."
          );
          return true;
        }

        if (!isExplicitVoiceYes(normalized)) {
          sendVoiceAssistantMessage(
            "I need a clear confirmation before placing your order. Please say yes to place it, or no to cancel."
          );
          return true;
        }

        const currentCart = await getCart();

        if (!currentCart?.items?.length) {
          setCart(null);
          voiceCheckoutStepRef.current = "idle";
          voiceCheckoutCartSignatureRef.current = "";
          sendVoiceAssistantMessage(
            "Your cart is empty, so I cannot place an order."
          );
          return true;
        }

        const currentSignature = getVoiceCartSignature(currentCart);

        if (currentSignature !== voiceCheckoutCartSignatureRef.current) {
          setCart(currentCart);
          voiceCheckoutCartSignatureRef.current = currentSignature;
          voiceCheckoutStepRef.current = "awaiting_address_change";

          const deliveryFee = 30;
          const total = Number(currentCart.subtotal || 0) + deliveryFee;
          const itemLines = currentCart.items.map(
            (item) =>
              `${item.quantity} ${item.dish_name}, ${formatVoicePrice(item.item_total)}`
          );

          sendVoiceAssistantMessage(
            `Your cart has changed. Here is the updated order summary. ${itemLines.join(". ")}. Subtotal ${formatVoicePrice(currentCart.subtotal)}. Delivery fee ${formatVoicePrice(deliveryFee)}. Total ${formatVoicePrice(total)}. Would you like to change your delivery address? Please say yes or no.`
          );

          return true;
        }

        setCart(currentCart);

        const verifiedAddress = (
          profile?.address ||
          deliveryAddress ||
          ""
        ).trim();

        const result = await handlePlaceOrder(
          currentCart,
          verifiedAddress
        );

        if (result?.preview) {
          voiceCheckoutStepRef.current = "idle";
          voiceCheckoutCartSignatureRef.current = "";
          sendVoiceAssistantMessage(
            "Your order preview is ready. Please review the items and total on screen, then tap Confirm Order to place your order."
          );
        } else {
          voiceCheckoutStepRef.current = "idle";
          voiceCheckoutCartSignatureRef.current = "";
          sendVoiceAssistantMessage(
            "I couldn't complete your order. Please check the message on your screen and try again."
          );
        }

        return true;
      }

      return true;
    } catch (err) {
      setError(err.message || "Voice checkout could not continue.");
      sendVoiceAssistantMessage(
        err.message || "Something went wrong. Please try again."
      );
      return true;
    } finally {
      voiceCheckoutBusyRef.current = false;
    }
  };

  // AI ASSISTANT CHAT
  const handleSendAIMessage = async (e, spokenMessage = null) => {
    e?.preventDefault();

    const isVoiceMessage = typeof spokenMessage === "string";
    const message = (isVoiceMessage ? spokenMessage : aiInput).trim();

    if (!message || aiLoading) return;

    // Handle address and confirmation answers locally.
    if (isVoiceMessage && voiceCheckoutStepRef.current !== "idle") {
      speechPauseRef.current = true;
      clearTimeout(recognitionRestartRef.current);

      const recognition = recognitionRef.current;
      recognitionRef.current = null;

      try {
        recognition?.stop();
      } catch {}

      setIsListening(false);
      await handleVoiceCheckoutMessage(message);
      return;
    }

    setError("");

    // Pause continuous recognition while processing a voice request.
    if (isVoiceMessage) {
      speechPauseRef.current = true;
      clearTimeout(recognitionRestartRef.current);

      const recognition = recognitionRef.current;
      recognitionRef.current = null;

      try {
        recognition?.stop();
      } catch {}

      setIsListening(false);
    }

    // Remember the cart before the AI operation.
    let previousCartSignature = "";

    if (isVoiceMessage) {
      try {
        const previousCart = await getCart();
        previousCartSignature = getVoiceCartSignature(previousCart);
      } catch {
        previousCartSignature = "";
      }
    }

    const history = aiMessages
      .filter(
        (item) =>
          !item.isError &&
          (item.role === "user" || item.role === "assistant")
      )
      .map(({ role, content, selection_options }) => ({
        role,
        content,
        ...(selection_options ? { selection_options } : {}),
      }));

    setAiMessages((previous) => [
      ...previous,
      { role: "user", content: message },
    ]);

    if (!isVoiceMessage) {
      setAiInput("");
    }

    setAiLoading(true);

    try {
      const response = await chatWithAI(message, history);
      const reply = response.reply || "I couldn't generate a response.";

      // Fetch the real backend cart after the AI operation.
      let latestCart = null;

      try {
        latestCart = await getCart();
      } catch {
        latestCart = null;
      }

      setCart(latestCart?.items?.length ? latestCart : null);

      const latestSignature = getVoiceCartSignature(latestCart);
      const cartChanged =
        isVoiceMessage &&
        latestCart?.items?.length > 0 &&
        latestSignature !== previousCartSignature;

      setAiMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: reply,
          selection_options: response.selection_options || null,
        },
      ]);

      if (cartChanged) {
        voiceCheckoutCartSignatureRef.current = latestSignature;

        const savedAddress = (
          deliveryAddress ||
          profile?.address ||
          ""
        ).trim();

        const deliveryFee = 30;
        const total = Number(latestCart.subtotal || 0) + deliveryFee;

        const itemLines = latestCart.items.map(
          (item) =>
            `${item.quantity} ${item.dish_name} at ${formatVoicePrice(item.price)} each, line total ${formatVoicePrice(item.item_total)}`
        );

        const summary =
          `Your cart has been updated. Here is your order summary. ` +
          `${itemLines.join(". ")}. ` +
          `Subtotal ${formatVoicePrice(latestCart.subtotal)}. ` +
          `Delivery fee ${formatVoicePrice(deliveryFee)}. ` +
          `Total ${formatVoicePrice(total)}.`;

        if (savedAddress) {
          voiceCheckoutStepRef.current = "awaiting_address_change";

          sendVoiceAssistantMessage(
            `${summary} Your saved delivery address is ${savedAddress}. Would you like to change your delivery address? Please say yes or no.`
          );
        } else {
          voiceCheckoutStepRef.current = "awaiting_new_address";

          sendVoiceAssistantMessage(
            `${summary} You don't have a saved delivery address. Please speak your complete delivery address.`
          );
        }
      } else {
        speakAssistantResponse(reply);
      }

      if (!isVoiceMessage) {
        await loadCart();
      }
    } catch (err) {
      const errorMessage =
        err.message ||
        "Sorry, I couldn't connect to the AI assistant. Please try again.";

      speakAssistantResponse(errorMessage);

      setAiMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: errorMessage,
          isError: true,
        },
      ]);
    } finally {
      setAiLoading(false);

      // Resume hands-free listening when speech output is disabled.
      if (isVoiceMessage && handsFreeRef.current && !voiceRepliesRef.current) {
        speechPauseRef.current = false;

        recognitionRestartRef.current = setTimeout(() => {
          if (handsFreeRef.current && !recognitionRef.current) {
            startVoiceInput(true);
          }
        }, 500);
      }
    }
  };

  // SEND A SUGGESTED PROMPT
  const handleSuggestedPrompt = (prompt) => {
    setAiInput(prompt);
  };

  // LOGOUT
  const handleLogout = () => {
    stopVoiceInput();
    voiceRepliesRef.current = false;
    stopSpeaking();

    logoutUser();
    welcomeAnnouncedRef.current = null;

    setUser(null);
    setProfile(null);
    setProfileForm({
      city: "",
      address: "",
      diet: "veg",
      allergens: [],
      default_budget: 700,
    });
    setDeliveryAddress("");
    setRestaurants([]);
    setSelectedRestaurant(null);
    setMenu([]);
    setCart(null);
    setOrders([]);
    setLastOrder(null);
    setTrackingInfo(null);
    setTrackingOrderId(null);
    setAiMessages([]);
    setAiInput("");
    setAiLoading(false);
    setEmail("");
    setPassword("");
    setSearch("");
    setCuisineFilter("All");
    setActiveTab("restaurants");
    setError("");
    setNotice("");
  };

  // OPEN RESTAURANT
  const openRestaurant = async (restaurant) => {
    setSelectedRestaurant(restaurant);
    setMenu([]);
    setError("");
    setNotice("");
    setActiveTab("menu");
    setMenuLoading(true);

    try {
      const data = await getRestaurantMenu(restaurant.id);
      setMenu(data.dishes || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setMenuLoading(false);
    }
  };

  // ADD TO CART
  const handleAddToCart = async (dish) => {
    if (actionLoading) return;

    setActionLoading(true);
    setError("");
    setNotice("");

    try {
      const data = await addToCart(dish.id, 1);

      setCart(data);
      setNotice(`${dish.name} added to your cart.`);
    } catch (err) {
      const errorMessage = (err.message || "").toLowerCase();

      if (errorMessage.includes("another restaurant")) {
        const shouldSwitch = window.confirm(
          "Your cart contains items from another restaurant.\n\n" +
          "Do you want to clear your existing cart and add this dish instead?"
        );

        if (shouldSwitch) {
          try {
            await clearCart();

            setCart(null);

            const data = await addToCart(dish.id, 1);

            setCart(data);
            setError("");
            setNotice(
              `Your cart has been switched. ${dish.name} added successfully.`
            );
          } catch (switchError) {
            setError(switchError.message || "Unable to switch restaurants.");
          }
        } else {
          setNotice("Your existing cart has been kept unchanged.");
        }
      } else {
        setError(err.message || "Unable to add this dish to your cart.");
      }
    } finally {
      setActionLoading(false);
    }
  };

  // CHANGE QUANTITY
  const handleQuantityChange = async (item, quantity) => {
    if (actionLoading) return;

    setActionLoading(true);
    setError("");

    try {
      if (quantity < 1) {
        const result = await removeCartItem(item.id);
        setCart(result.items?.length ? result : null);
      } else {
        const data = await updateCartItem(item.id, quantity);
        setCart(data);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  // REMOVE CART ITEM
  const handleRemoveItem = async (item) => {
    if (actionLoading) return;

    setActionLoading(true);
    setError("");

    try {
      const result = await removeCartItem(item.id);
      setCart(result.items?.length ? result : null);
      setNotice(`${item.dish_name} removed from your cart.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  // CLEAR CART
  const handleClearCart = async () => {
    if (actionLoading || placingOrder) return;

    setActionLoading(true);
    setError("");

    try {
      await clearCart();
      setCart(null);
      setNotice("Your cart has been cleared.");
    } catch (err) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  // DETECT CURRENT LOCATION
  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError("Location is not supported by this browser.");
      return;
    }

    setLocationLoading(true);
    setError("");
    setNotice("");

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        try {
          const { latitude, longitude } = position.coords;

          const params = new URLSearchParams({
            format: "jsonv2",
            lat: latitude,
            lon: longitude,
            addressdetails: "1",
            "accept-language": "en",
          });

          const response = await fetch(
            `https://nominatim.openstreetmap.org/reverse?${params}`
          );

          if (!response.ok) {
            throw new Error("Unable to find your address. Please try again.");
          }

          const data = await response.json();
          const a = data.address || {};

          const address = [
            a.house_number,
            a.building,
            a.road,
            a.neighbourhood || a.residential,
            a.suburb || a.city_district,
            a.city || a.town || a.village || a.municipality,
            a.state,
            a.postcode,
            a.country,
          ].filter(Boolean).filter((value, index, values) =>
            values.indexOf(value) === index
          ).join(", ");

          if (!address) {
            throw new Error("No readable address found. Please enter it manually.");
          }

          setDeliveryAddress(address);
          setNotice("Location detected. Please verify your house number and delivery address.");
        } catch (err) {
          setError(err.message);
        } finally {
          setLocationLoading(false);
        }
      },
      (err) => {
        setLocationLoading(false);

        if (err.code === 1) {
          setError("Location permission denied. Please allow location access in your browser.");
        } else if (err.code === 2) {
          setError("Your current location is unavailable. Please try again.");
        } else {
          setError("Location request timed out. Please try again.");
        }
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 60000,
      }
    );
  };

  // SAVE DELIVERY ADDRESS
  const handleSaveAddress = async () => {
    const address = deliveryAddress.trim();

    if (!address) {
      setError("Please enter your complete delivery address.");
      return false;
    }

    setAddressSaving(true);
    setError("");
    setNotice("");

    try {
      const data = await updateProfile({ address });

      setProfile(data);
      setDeliveryAddress(data.address || address);

      const updatedUser = { ...user, ...data };
      setUser(updatedUser);
      localStorage.setItem("user", JSON.stringify(updatedUser));

      setProfileForm((previous) => ({
        ...previous,
        address: data.address || address,
      }));

      setNotice("Delivery address saved successfully.");
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setAddressSaving(false);
    }
  };

  // GENERATE SECURE ORDER PREVIEW
  const handlePlaceOrder = async (
    currentCart = cart,
    addressOverride = deliveryAddress
  ) => {
    if (placingOrder || actionLoading || !currentCart?.items?.length) return null;

    const address = (addressOverride || "").trim();

    if (!address) {
      setError("Please enter your delivery address before continuing.");
      return null;
    }

    setPlacingOrder(true);
    setError("");
    setNotice("");
    setOrderPreview(null);
    setAdditionalConsent(false);

    try {
      const savedProfile = await updateProfile({ address });

      setProfile(savedProfile);
      setDeliveryAddress(savedProfile.address || address);

      const updatedUser = { ...user, ...savedProfile };
      setUser(updatedUser);
      localStorage.setItem("user", JSON.stringify(updatedUser));

      setProfileForm((previous) => ({
        ...previous,
        address: savedProfile.address || address,
      }));

      const preview = await previewOrder(savedProfile.address || address);

      setOrderPreview(preview);
      setNotice("Order preview ready. Review the details before confirming.");
      return { preview };
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setPlacingOrder(false);
    }
  };

  // EXPLICITLY CONFIRM ORDER
  const handleConfirmOrder = async () => {
    if (placingOrder || !orderPreview?.confirmation_id) return;

    if (
      orderPreview.requires_additional_consent &&
      !additionalConsent
    ) {
      setError("Please provide additional consent for orders above ?2,000.");
      return;
    }

    setPlacingOrder(true);
    setError("");
    setNotice("");

    try {
      const order = await confirmOrder(
        orderPreview.confirmation_id,
        additionalConsent
      );

      setLastOrder(order);
      setOrderPreview(null);
      setAdditionalConsent(false);
      setCart(null);
      setTrackingInfo(null);
      setActiveTab("confirmation");
      setNotice("Your order has been placed successfully.");

      try {
        const history = await getOrders();
        setOrders(history.orders || []);
      } catch (historyError) {
        console.error("Order history refresh failed:", historyError);
      }

      return order;
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setPlacingOrder(false);
    }
  };

  // TRACK ORDER
  const handleTrackOrder = async (orderId) => {
    setTrackingOrderId(orderId);
    setTrackingInfo(null);
    setError("");

    try {
      const data = await trackOrder(orderId);
      setTrackingInfo(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setTrackingOrderId(null);
    }
  };


  // CANCEL ORDER
  const handleCancelOrder = async (orderId) => {
    const confirmed = window.confirm(
      `Are you sure you want to cancel order #${orderId}?`
    );

    if (!confirmed) return;

    setError("");
    setNotice("");

    try {
      await cancelOrder(orderId);

      setNotice(`Order #${orderId} cancelled successfully.`);
      setTrackingInfo(null);

      await loadOrders();

      if (lastOrder?.id === orderId) {
        setLastOrder((previous) =>
          previous ? { ...previous, status: "CANCELLED" } : previous
        );
      }
    } catch (err) {
      setError(err.message);
    }
  };

  // CUISINE OPTIONS
  const cuisines = useMemo(() => {
    return [
      "All",
      ...new Set(
        restaurants
          .map((restaurant) => restaurant.cuisine)
          .filter(Boolean)
      ),
    ];
  }, [restaurants]);

  // FILTER RESTAURANTS
  const filteredRestaurants = useMemo(() => {
    return restaurants.filter((restaurant) => {
      const searchText = search.toLowerCase();

      const matchesSearch =
        (restaurant.name || "").toLowerCase().includes(searchText) ||
        (restaurant.city || "").toLowerCase().includes(searchText) ||
        (restaurant.cuisine || "").toLowerCase().includes(searchText);

      const matchesCuisine =
        cuisineFilter === "All" ||
        restaurant.cuisine === cuisineFilter;

      return matchesSearch && matchesCuisine;
    });
  }, [restaurants, search, cuisineFilter]);

  // LOGIN SCREEN
  if (!user) {
    return (
      <div className="login-page">
        <div className="login-card">
          <img
            src="/genie-logo.png"
            alt="Twiggy Genie mascot"
            className="login-genie-logo"
          />

          <h1>Twiggy Genie</h1>

          <p className="login-tagline">
            Good food. Great mood. Delivered.
          </p>

          <div className="google-login-container">
            <div ref={googleButtonRef}></div>

            {!import.meta.env.VITE_GOOGLE_CLIENT_ID && (
              <p className="google-login-hint">
                Google sign-in will be available after configuration.
              </p>
            )}
          </div>

          <div className="login-method-tabs">
            <button
              type="button"
              className={loginMethod === "email" ? "active" : ""}
              onClick={() => {
                setLoginMethod("email");
                setError("");
                setNotice("");
              }}
            >
              Email Login
            </button>

            <button
              type="button"
              className={loginMethod === "phone" ? "active" : ""}
              onClick={() => {
                setLoginMethod("phone");
                setError("");
                setNotice("");
              }}
            >
              Phone Login
            </button>
          </div>

          {loginMethod === "email" ? (
            <form onSubmit={authMode === "register" ? handleRegister : handleLogin}>
              <label>Email Address</label>

              <input
                type="email"
                placeholder="Enter your email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />

              <label>Password</label>

              <input
                type="password"
                placeholder="Enter your password (minimum 8 characters)"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                minLength={8}
                required
              />

              {authMode === "register" && (
                <>
                              <label>Full Name</label>
            <input
              type="text"
              placeholder="Enter your full name"
              value={registerFullName}
              onChange={(e) => setRegisterFullName(e.target.value)}
              minLength={2}
              maxLength={120}
              autoComplete="name"
              required
            />

            <label>City</label>
                  <select
                    value={registerCity}
                    onChange={(e) => setRegisterCity(e.target.value)}
                    required
                  >
                    <option value="">Select your city</option>
                    <option value="Bengaluru">Bengaluru</option>
                    <option value="Chennai">Chennai</option>
                    <option value="Delhi">Delhi</option>
                    <option value="Hyderabad">Hyderabad</option>
                    <option value="Mumbai">Mumbai</option>
                    <option value="Pune">Pune</option>
                  </select>
                </>
              )}

              {error && (
                <div className="error-message">{error}</div>
              )}

              <button
                type="submit"
                className="primary-button login-submit"
                disabled={loginLoading}
              >
{loginLoading ? (authMode === "register" ? "Creating account..." : "Logging in...") : (authMode === "register" ? "Create Account" : "Login")}
              </button>

              <button
                type="button"
                className="login-back-button"
                onClick={() => {
                  setAuthMode(authMode === "login" ? "register" : "login");
                  setPassword("");
                  setError("");
                  setNotice("");
                }}
              >
                {authMode === "login"
                  ? "New here? Create an account"
                  : "Already have an account? Login"}
              </button>
            </form>
          ) : (
            <form
              onSubmit={
                confirmationResult
                  ? handleVerifyPhoneOtp
                  : handleSendPhoneOtp
              }
            >
              {!confirmationResult ? (
                <>
                  <label>Mobile Number</label>

                  <div className="phone-number-input">
                    <span>+91</span>
                    <input
                      type="tel"
                      inputMode="numeric"
                      placeholder="10-digit mobile number"
                      value={phoneNumber}
                      onChange={(e) =>
                        setPhoneNumber(
                          e.target.value.replace(/\D/g, "").slice(0, 10)
                        )
                      }
                      maxLength={10}
                      required
                    />
                  </div>

                  <div id="phone-recaptcha"></div>

                  <button
                    type="submit"
                    className="primary-button login-submit"
                    disabled={otpLoading}
                  >
                    {otpLoading ? "Sending OTP..." : "Send OTP"}
                  </button>
                </>
              ) : (
                <>
                  <label>Enter OTP</label>

                  <input
                    type="text"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    placeholder="Enter 6-digit OTP"
                    value={otpCode}
                    onChange={(e) =>
                      setOtpCode(
                        e.target.value.replace(/\D/g, "").slice(0, 6)
                      )
                    }
                    maxLength={6}
                    required
                  />

                  <button
                    type="submit"
                    className="primary-button login-submit"
                    disabled={otpLoading}
                  >
                    {otpLoading ? "Verifying..." : "Verify OTP"}
                  </button>

                  <button
                    type="button"
                    className="login-back-button"
                    onClick={() => {
                      setConfirmationResult(null);
                      setOtpCode("");
                      setError("");
                      setNotice("");
                      recaptchaVerifierRef.current?.clear();
                      recaptchaVerifierRef.current = null;
                    }}
                  >
                    Change mobile number
                  </button>
                </>
              )}

              {error && (
                <div className="error-message">{error}</div>
              )}
            </form>
          )}

          {notice && (
            <div className="login-notice">{notice}</div>
          )}

          <p className="login-footer">
            Powered by AI ? FastAPI ? MCP
          </p>
        </div>
      </div>
    );
  }

  // MAIN APPLICATION
  return (
    <div className="dashboard">
      {/* HEADER */}
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <img
              src="/genie-logo.png"
              alt="Twiggy Genie"
              className="header-genie-logo"
            />

            <div className="brand-text">
              <h2>Twiggy Genie</h2>
              <span>Food, made easy.</span>
            </div>
          </div>

          <div className="header-user">
            <div className="user-avatar">
              {user.email?.charAt(0).toUpperCase()}
            </div>

            <div className="user-info">
              <strong>{user.email}</strong>
              <span>{profile?.city || user.city || "Your location"}</span>
            </div>

            <button
              type="button"
              className="welcome-audio-button"
              onClick={speakWelcomeMessage}
              aria-label="Replay Twiggy welcome and voice instructions"
            >
              Hear Instructions
            </button>

            <button
              className="logout-button"
              onClick={handleLogout}
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      {/* MAIN CONTENT */}
      <main className="dashboard-content">
        {/* HERO */}
        {activeTab === "restaurants" && (
          <section className="home-hero">
            <div className="hero-content">
              <span className="hero-label">
                WELCOME TO TWIGGY GENIE
              </span>

              <h1>
                Good food makes
                <br />
                everything better.
              </h1>

              <p>Discover your next favourite meal.</p>

              <div className="hero-search">
                <span>🔍</span>

                <input
                  type="text"
                  placeholder="Search restaurants, cuisines..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>

              <div className="hero-location">
                <span>📍</span>
                Delivering in {profile?.city || user.city || "your city"}
              </div>
            </div>

            <div className="hero-image">
              <img
                src="https://images.unsplash.com/photo-1547592180-85f173990554?w=900&auto=format&fit=crop"
                alt="Fresh food"
              />
            </div>
          </section>
        )}

        {/* USER WELCOME */}
        <section className="welcome-section">
          <div>
            <span className="eyebrow">YOUR FOOD, YOUR WAY</span>
            <h1>
              Hello, {user.full_name || user.email?.split("@")[0]}!
            </h1>
            <p>What would you like to eat today?</p>
          </div>

          <div className="budget-card">
            <span>Your food budget</span>
            <strong>
              {"\u20B9"}{profile?.default_budget ?? user.default_budget ?? 0}
            </strong>
            <small>
              {profile?.diet || user.diet || "Diet preference not set"}
            </small>
          </div>
        </section>

        {/* ALERTS */}
        {error && (
          <div className="alert alert-error">
            <span>{error}</span>
            <button onClick={() => setError("")}>×</button>
          </div>
        )}

        {notice && (
          <div className="alert alert-success">
            <span>{notice}</span>
            <button onClick={() => setNotice("")}>×</button>
          </div>
        )}

        {/* NAVIGATION */}
        <nav className="dashboard-nav">
          <button
            className={activeTab === "restaurants" ? "active" : ""}
            onClick={() => setActiveTab("restaurants")}
          >
            Discover
          </button>

          <button
            className={activeTab === "menu" ? "active" : ""}
            onClick={() => {
              if (selectedRestaurant) setActiveTab("menu");
            }}
            disabled={!selectedRestaurant}
          >
            Menu
          </button>

          <button
            className={activeTab === "cart" ? "active" : ""}
            onClick={() => {
              setActiveTab("cart");
              loadCart();
            }}
          >
            My Cart ({cart?.total_items || 0})
          </button>

          <button
            className={activeTab === "orders" ? "active" : ""}
            onClick={() => {
              setActiveTab("orders");
              loadOrders();
            }}
          >
            My Orders
          </button>

          <button
            className={activeTab === "profile" ? "active" : ""}
            onClick={() => {
              setActiveTab("profile");
              loadProfile();
            }}
          >
            My Profile
          </button>

          <button
            className={activeTab === "ai" ? "active" : ""}
            onClick={() => {
              setActiveTab("ai");
              setError("");
              setNotice("");
            }}
          >
            ✨ AI Assistant
          </button>
        </nav>

        {/* CUISINES */}
        {activeTab === "restaurants" && (
          <section className="cuisine-section">
            <div className="section-heading">
              <div>
                <h2>Explore by cuisine</h2>
                <p>Find something you'll love.</p>
              </div>
            </div>

            <div className="cuisine-list">
              {cuisines
                .filter((cuisine) => cuisine !== "All")
                .slice(0, 10)
                .map((cuisine) => (
                  <button
                    key={cuisine}
                    className={`cuisine-item ${
                      cuisineFilter === cuisine ? "selected" : ""
                    }`}
                    onClick={() =>
                      setCuisineFilter(
                        cuisineFilter === cuisine ? "All" : cuisine
                      )
                    }
                  >
                    <span className="cuisine-icon">
                      {getCuisineIcon(cuisine)}
                    </span>
                    <span>{cuisine}</span>
                  </button>
                ))}
            </div>
          </section>
        )}

        {/* RESTAURANT LIST */}
        {activeTab === "restaurants" && (
          <section className="content-section">
            <div className="section-heading">
              <div>
                <h2>Restaurants near you</h2>
                <p>Discover delicious food around you.</p>
              </div>

              <span className="result-count">
                {filteredRestaurants.length} restaurants
              </span>
            </div>

            <div className="filter-bar">
              <input
                type="text"
                placeholder="Search restaurants, city or cuisine..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />

              <select
                value={cuisineFilter}
                onChange={(e) => setCuisineFilter(e.target.value)}
              >
                {cuisines.map((cuisine) => (
                  <option key={cuisine} value={cuisine}>
                    {cuisine}
                  </option>
                ))}
              </select>
            </div>

            {restaurantsLoading ? (
              <div className="loading-state">Loading restaurants...</div>
            ) : filteredRestaurants.length === 0 ? (
              <div className="empty-state">
                <h3>No restaurants found</h3>
                <p>Try another search or cuisine.</p>
              </div>
            ) : (
              <div className="restaurant-grid">
                {filteredRestaurants.map((restaurant) => (
                  <article className="restaurant-card" key={restaurant.id}>
                    <div className="restaurant-visual">
                      <img
                        className="restaurant-image"
                        src={getCuisineImage(restaurant.cuisine)}
                        alt={restaurant.cuisine}
                        loading="lazy"
                      />

                      <span className="cuisine-tag">
                        {restaurant.cuisine}
                      </span>

                      <span className="rating">
                        ★ {restaurant.rating ?? "N/A"}
                      </span>
                    </div>

                    <div className="restaurant-info">
                      <h3>{restaurant.name}</h3>

                      <p className="restaurant-location">
                        {restaurant.city}
                      </p>

                      <p className="restaurant-description">
                        {restaurant.description ||
                          "Freshly prepared food awaits you."}
                      </p>

                      <div className="restaurant-meta">
                        <span>
                          {restaurant.open_hours || "Hours unavailable"}
                        </span>

                        <span className={restaurant.is_open ? "open" : "closed"}>
                          {restaurant.is_open ? "Open" : "Closed"}
                        </span>
                      </div>

                      <button
                        className="primary-button"
                        disabled={!restaurant.is_open}
                        onClick={() => openRestaurant(restaurant)}
                      >
                        View Menu
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        {/* RESTAURANT MENU */}
        {activeTab === "menu" && selectedRestaurant && (
          <section className="content-section">
            <div className="section-heading">
              <div>
                <button
                  className="back-button"
                  onClick={() => setActiveTab("restaurants")}
                >
                  ← Back to restaurants
                </button>

                <h2>{selectedRestaurant.name}</h2>

                <p>
                  {selectedRestaurant.cuisine} Â· {selectedRestaurant.city}
                </p>
              </div>

              <span className="result-count">
                {menu.length} dishes
              </span>
            </div>

            {menuLoading ? (
              <div className="loading-state">Loading menu...</div>
            ) : menu.length === 0 ? (
              <div className="empty-state">
                <h3>No dishes available</h3>
              </div>
            ) : (
              <div className="menu-grid">
                {menu.map((dish) => (
                  <article className="dish-card" key={dish.id}>
                    <div className="dish-top">
                      <span
                        className={
                          dish.is_veg ? "veg-indicator" : "nonveg-indicator"
                        }
                      >
                        {dish.is_veg ? "VEG" : "NON-VEG"}
                      </span>

                      {dish.rating != null && (
                        <span className="dish-rating">
                          ★ {dish.rating}
                        </span>
                      )}
                    </div>

                    <h3>{dish.name}</h3>

                    <p className="dish-description">
                      {dish.description || "Freshly prepared dish."}
                    </p>

                    <div className="dish-details">
                      <strong>{formatPrice(dish.price)}</strong>

                      {dish.prep_minutes != null && (
                        <small>{dish.prep_minutes} min</small>
                      )}
                    </div>

                    {dish.jain_friendly && (
                      <span className="diet-tag">Jain friendly</span>
                    )}

                    {dish.allergens?.length > 0 && (
                      <p className="allergen-text">
                        Allergens: {dish.allergens.join(", ")}
                      </p>
                    )}

                    <button
                      className="primary-button"
                      disabled={!dish.is_available || actionLoading}
                      onClick={() => handleAddToCart(dish)}
                    >
                      {!dish.is_available
                        ? "Unavailable"
                        : actionLoading
                          ? "Please wait..."
                          : "Add to Cart"}
                    </button>
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        {/* CART AND CHECKOUT */}
        {activeTab === "cart" && (
          <section className="content-section">
            <div className="section-heading">
              <div>
                <h2>Your Cart</h2>
                <p>Review your selected dishes.</p>
              </div>

              {cart?.items?.length > 0 && (
                <button
                  className="clear-cart-button"
                  onClick={handleClearCart}
                  disabled={actionLoading || placingOrder}
                >
                  Clear Cart
                </button>
              )}
            </div>

            {cartLoading ? (
              <div className="loading-state">Loading cart...</div>
            ) : !cart || cart.items.length === 0 ? (
              <div className="empty-state">
                <h3>Your cart is empty</h3>
                <p>Explore restaurants and add something delicious.</p>

                <button
                  className="primary-button"
                  onClick={() => setActiveTab("restaurants")}
                >
                  Explore Restaurants
                </button>
              </div>
            ) : (
              <div className="cart-layout">
                <div className="cart-items">
                  <div className="cart-restaurant">
                    Ordering from: <strong>{cart.restaurant_name}</strong>
                  </div>

                  {cart.items.map((item) => (
                    <div className="cart-item" key={item.id}>
                      <div className="cart-item-info">
                        <h3>{item.dish_name}</h3>
                        <p>{formatPrice(item.price)} each</p>
                        <strong>{formatPrice(item.item_total)}</strong>
                      </div>

                      <div className="cart-controls">
                        <button
                          onClick={() =>
                            handleQuantityChange(item, item.quantity - 1)
                          }
                          disabled={actionLoading || placingOrder}
                        >
                          −
                        </button>

                        <span>{item.quantity}</span>

                        <button
                          onClick={() =>
                            handleQuantityChange(item, item.quantity + 1)
                          }
                          disabled={
                            actionLoading ||
                            placingOrder ||
                            item.quantity >= 50
                          }
                        >
                          +
                        </button>

                        <button
                          className="remove-button"
                          onClick={() => handleRemoveItem(item)}
                          disabled={actionLoading || placingOrder}
                        >
                          Remove
                        </button>
                      </div>
                    </div>
                  ))}
                </div>

                <aside className="cart-summary">
                  <h3>Delivery Details</h3>

                  <div className="address-panel">
                    <label htmlFor="delivery-address">
                      Complete delivery address
                    </label>

                    <button
                      type="button"
                      className="save-address-button"
                      onClick={handleUseCurrentLocation}
                      disabled={
                        locationLoading ||
                        profileLoading ||
                        addressSaving ||
                        placingOrder
                      }
                    >
                      {locationLoading
                        ? "Detecting your location..."
                        : "Use Current Location"}
                    </button>

                    {profileLoading ? (
                      <p>Loading your profile...</p>
                    ) : (
                      <div className="address-autocomplete">
                        <textarea
                          id="delivery-address"
                          rows="4"
                          value={deliveryAddress}
                          onChange={(e) => {
                          const value = e.target.value;
                          setDeliveryAddress(value);

                          if (value.trim().length < 3) {
                            setAddressSuggestions([]);
                            setShowAddressSuggestions(false);
                            setSuggestionsLoading(false);
                          } else {
                            setShowAddressSuggestions(true);
                          }
                        }}
                          onFocus={() => setShowAddressSuggestions(true)}
                          placeholder="Enter house number, street, locality, landmark and city..."
                        />

                        {suggestionsLoading && (
                          <p className="address-help">Searching addresses...</p>
                        )}

                        {showAddressSuggestions && addressSuggestions.length > 0 && (
                          <div className="address-suggestions">
                            {addressSuggestions.map((suggestion, index) => (
                              <button
                                key={`${suggestion.label}-${index}`}
                                type="button"
                                className="address-suggestion"
                                onClick={() => {
                                  setDeliveryAddress(suggestion.label);
                                  setAddressSuggestions([]);
                                  setShowAddressSuggestions(false);
                                }}
                              >
                                {suggestion.label}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    )}

                    <p className="address-help">
                      Your saved address will be used for your order.
                    </p>

                    <button
                      type="button"
                      className="save-address-button"
                      onClick={handleSaveAddress}
                      disabled={
                        addressSaving ||
                        profileLoading ||
                        placingOrder
                      }
                    >
                      {addressSaving ? "Saving..." : "Save Address"}
                    </button>
                  </div>

                  <h3>Order Summary</h3>

                  <div className="summary-row">
                    <span>Total items</span>
                    <strong>{cart.total_items}</strong>
                  </div>

                  <div className="summary-row">
                    <span>Subtotal</span>
                    <strong>{formatPrice(cart.subtotal)}</strong>
                  </div>

                  <div className="summary-row">
                    <span>Delivery fee</span>
                    <strong>{formatPrice(DELIVERY_FEE)}</strong>
                  </div>

                  <div className="summary-total">
                    <span>Total</span>
                    <strong>
                      {formatPrice(Number(cart.subtotal) + DELIVERY_FEE)}
                    </strong>
                  </div>

                  <p className="summary-note">
                    Final amount is calculated by the server when your order
                    is placed.
                  </p>

                  {orderPreview && (
                    <div className="order-preview-panel">
                      <h3>Review Your Order</h3>

                      <p>
                        <strong>Restaurant:</strong>{" "}
                        {orderPreview.restaurant}
                      </p>

                      <p>
                        <strong>Delivery address:</strong>{" "}
                        {orderPreview.delivery_address}
                      </p>

                      <h4>Items</h4>

                      {orderPreview.items.map((item, index) => (
                        <div
                          className="summary-row"
                          key={item.dish_id || index}
                        >
                          <span>
                            {item.dish_name} ? {item.quantity}
                          </span>
                          <strong>{formatPrice(item.item_total)}</strong>
                        </div>
                      ))}

                      <div className="summary-row">
                        <span>Subtotal</span>
                        <strong>{formatPrice(orderPreview.subtotal)}</strong>
                      </div>

                      <div className="summary-row">
                        <span>Delivery fee</span>
                        <strong>{formatPrice(orderPreview.delivery_fee)}</strong>
                      </div>

                      <div className="summary-total">
                        <span>Final total</span>
                        <strong>{formatPrice(orderPreview.total_amount)}</strong>
                      </div>

                      <p>
                        Estimated delivery:{" "}
                        {orderPreview.estimated_delivery_minutes} minutes
                      </p>

                      {orderPreview.requires_additional_consent && (
                        <label className="consent-label">
                          <input
                            type="checkbox"
                            checked={additionalConsent}
                            onChange={(e) =>
                              setAdditionalConsent(e.target.checked)
                            }
                          />
                          I explicitly agree to this order total above ?2,000.
                        </label>
                      )}

                      <button
                        type="button"
                        className="primary-button checkout-button"
                        onClick={handleConfirmOrder}
                        disabled={
                          placingOrder ||
                          (orderPreview.requires_additional_consent &&
                            !additionalConsent)
                        }
                      >
                        {placingOrder ? "Confirming..." : "Confirm Order"}
                      </button>

                      <button
                        type="button"
                        className="save-address-button"
                        onClick={() => {
                          setOrderPreview(null);
                          setAdditionalConsent(false);
                          setNotice("");
                        }}
                        disabled={placingOrder}
                      >
                        Cancel Preview
                      </button>
                    </div>
                  )}

                  {!orderPreview && (
                    <button
                      type="button"
                      className="primary-button checkout-button"
                      onClick={() => handlePlaceOrder()}
                      disabled={
                        placingOrder ||
                        actionLoading ||
                        !deliveryAddress.trim() ||
                        profileLoading
                      }
                    >
                      {placingOrder ? "Preparing Preview..." : "Place Order"}
                    </button>
                  )}
                </aside>
              </div>
            )}
          </section>
        )}

        {/* ORDER CONFIRMATION */}
        {activeTab === "confirmation" && lastOrder && (
          <section className="content-section">
            <div className="order-confirmation">
              <div className="confirmation-icon">✓</div>

              <span className="eyebrow">ORDER CONFIRMED</span>

              <h2>Your food is on its way!</h2>

              <p>
                Your order has been successfully placed with Twiggy Genie.
              </p>

              <div className="order-confirmation-details">
                <div>
                  <span>Order ID</span>
                  <strong>#{lastOrder.id}</strong>
                </div>

                <div>
                  <span>Restaurant</span>
                  <strong>{lastOrder.restaurant_name}</strong>
                </div>

                <div>
                  <span>Order Status</span>
                  <strong>{lastOrder.status}</strong>
                </div>

                <div>
                  <span>Estimated delivery</span>
                  <strong>
                    {lastOrder.estimated_delivery_minutes} minutes
                  </strong>
                </div>

                <div>
                  <span>Delivery address</span>
                  <strong>{lastOrder.delivery_address}</strong>
                </div>

                <div>
                  <span>Total amount</span>
                  <strong>{formatPrice(lastOrder.total_amount)}</strong>
                </div>
              </div>

              <div className="confirmation-actions">
                <button
                  className="primary-button"
                  onClick={() => {
                    setActiveTab("orders");
                    loadOrders();
                  }}
                >
                  View My Orders
                </button>

                <button
                  className="back-button"
                  onClick={() => setActiveTab("restaurants")}
                >
                  Continue Exploring
                </button>
              </div>
            </div>
          </section>
        )}

        {/* ORDER HISTORY */}
        {activeTab === "orders" && (
          <section className="content-section">
            <div className="section-heading">
              <div>
                <h2>My Orders</h2>
                <p>View and track your previous orders.</p>
              </div>

              <button
                className="back-button"
                onClick={loadOrders}
                disabled={ordersLoading}
              >
                Refresh Orders
              </button>
            </div>

            {ordersLoading ? (
              <div className="loading-state">Loading your orders...</div>
            ) : orders.length === 0 ? (
              <div className="empty-state">
                <h3>No orders yet</h3>
                <p>Your placed orders will appear here.</p>

                <button
                  className="primary-button"
                  onClick={() => setActiveTab("restaurants")}
                >
                  Explore Restaurants
                </button>
              </div>
            ) : (
              <div className="orders-list">
                {orders.map((order) => (
                  <article className="order-card" key={order.id}>
                    <div className="order-card-header">
                      <div>
                        <span>ORDER #{order.id}</span>
                        <h3>{order.restaurant_name}</h3>
                      </div>

                      <span
                        className={`order-status ${order.status?.toLowerCase()}`}
                      >
                        {order.status}
                      </span>
                    </div>

                    <div className="order-card-details">
                      <div>
                        <span>Items</span>
                        <strong>{order.items?.length || 0}</strong>
                      </div>

                      <div>
                        <span>Order total</span>
                        <strong>{formatPrice(order.total_amount)}</strong>
                      </div>

                      <div>
                        <span>Estimated delivery</span>
                        <strong>
                          {order.estimated_delivery_minutes} minutes
                        </strong>
                      </div>
                    </div>

                    <div className="order-card-items">
                      {order.items?.map((item) => (
                        <p key={item.id || item.dish_id}>
                          {item.dish_name} × {item.quantity}
                        </p>
                      ))}
                    </div>

                    <p className="order-address">
                      Delivery address: {order.delivery_address}
                    </p>

                    <div className="order-card-actions">
                      <button
                        className="order-action-button"
                        onClick={() => handleTrackOrder(order.id)}
                        disabled={trackingOrderId === order.id}
                      >
                        {trackingOrderId === order.id
                          ? "Checking..."
                          : "Track Order"}
                      </button>

                      {(order.status === "PLACED" ||
                        order.status === "ACCEPTED") && (
                        <button
                          className="order-cancel-button"
                          onClick={() => handleCancelOrder(order.id)}
                        >
                          Cancel Order
                        </button>
                      )}
                    </div>

                    {trackingInfo &&
                      trackingInfo.order_id === order.id && (
                        <div className="order-tracking-message">
                          <strong>Latest tracking information</strong>
                          <p>Status: {trackingInfo.status}</p>
                          <p>
                            {trackingInfo.message ||
                              trackingInfo.eta_message ||
                              "Order tracking information retrieved."}
                          </p>
                        </div>
                      )}
                  </article>
                ))}
              </div>
            )}
          </section>
        )}

        {/* MY PROFILE */}
        {activeTab === "profile" && (
          <section className="content-section">
            <div className="section-heading">
              <div>
                <h2>My Profile</h2>
                <p>Manage your personal details and food preferences.</p>
              </div>

              <button
                type="button"
                className="back-button"
                onClick={loadProfile}
                disabled={profileLoading || profileSaving}
              >
                Refresh Profile
              </button>
            </div>

            {profileLoading ? (
              <div className="loading-state">
                Loading your profile...
              </div>
            ) : !profile ? (
              <div className="empty-state">
                <h3>Unable to load your profile</h3>
                <p>Please try again.</p>

                <button
                  type="button"
                  className="primary-button"
                  onClick={loadProfile}
                >
                  Try Again
                </button>
              </div>
            ) : (
              <form
                className="profile-form"
                onSubmit={handleSaveProfile}
              >
                <div className="profile-form-grid">
                  <div className="profile-field">
                    <label htmlFor="profile-email">
                      Email Address
                    </label>

                    <input
                      id="profile-email"
                      type="email"
                      value={profile.email || ""}
                      disabled
                    />

                    <small>Email address cannot be changed here.</small>
                  </div>

                  <div className="profile-field">
                    <label htmlFor="profile-city">
                      City
                    </label>

                    <input
                      id="profile-city"
                      type="text"
                      value={profileForm.city}
                      onChange={(e) =>
                        setProfileForm((previous) => ({
                          ...previous,
                          city: e.target.value,
                        }))
                      }
                      placeholder="Enter your city"
                      maxLength={120}
                      required
                    />
                  </div>

                  <div className="profile-field full-width">
                    <label htmlFor="profile-address">
                      Complete Delivery Address
                    </label>

                    <textarea
                      id="profile-address"
                      rows="4"
                      value={profileForm.address}
                      onChange={(e) =>
                        setProfileForm((previous) => ({
                          ...previous,
                          address: e.target.value,
                        }))
                      }
                      placeholder="House number, street, locality, landmark..."
                      maxLength={500}
                      required
                    />
                  </div>

                  <div className="profile-field">
                    <label htmlFor="profile-diet">
                      Dietary Preference
                    </label>

                    <select
                      id="profile-diet"
                      value={profileForm.diet}
                      onChange={(e) =>
                        setProfileForm((previous) => ({
                          ...previous,
                          diet: e.target.value,
                        }))
                      }
                    >
                      <option value="veg">Vegetarian</option>
                      <option value="jain">Jain</option>
                      <option value="eggetarian">Eggetarian</option>
                      <option value="nonveg">Non-Vegetarian</option>
                    </select>
                  </div>

                  <div className="profile-field">
                    <label htmlFor="profile-budget">
                      Default Food Budget (₹)
                    </label>

                    <input
                      id="profile-budget"
                      type="number"
                      min="1"
                      step="1"
                      value={profileForm.default_budget}
                      onChange={(e) =>
                        setProfileForm((previous) => ({
                          ...previous,
                          default_budget: e.target.value,
                        }))
                      }
                      placeholder="Enter your budget"
                      required
                    />
                  </div>

                  <div className="profile-field full-width">
                    <label>Food Allergens</label>

                    <p className="profile-help">
                      Select all ingredients you are allergic to.
                    </p>

                    <div className="allergen-options">
                      {ALLERGEN_OPTIONS.map((allergen) => (
                        <label
                          className="allergen-option"
                          key={allergen}
                        >
                          <input
                            type="checkbox"
                            checked={profileForm.allergens.includes(allergen)}
                            onChange={(e) => {
                              setProfileForm((previous) => ({
                                ...previous,
                                allergens: e.target.checked
                                  ? [...previous.allergens, allergen]
                                  : previous.allergens.filter(
                                      (item) => item !== allergen
                                    ),
                              }));
                            }}
                          />

                          <span>
                            {allergen.charAt(0).toUpperCase() +
                              allergen.slice(1)}
                          </span>
                        </label>
                      ))}
                    </div>

                    <small>
                      Existing allergens outside this list are retained
                      when you save your profile.
                    </small>

                    {profileForm.allergens.length > 0 && (
                      <div className="selected-allergens">
                        <strong>Selected:</strong>{" "}
                        {profileForm.allergens.join(", ")}
                      </div>
                    )}
                  </div>
                </div>

                <div className="profile-form-actions">
                  <button
                    type="submit"
                    className="primary-button"
                    disabled={
                      profileSaving ||
                      profileLoading ||
                      !profileForm.city.trim() ||
                      !profileForm.address.trim() ||
                      !Number.isFinite(Number(profileForm.default_budget)) ||
                      Number(profileForm.default_budget) <= 0
                    }
                  >
                    {profileSaving
                      ? "Saving Profile..."
                      : "Save Profile"}
                  </button>
                </div>
              </form>
            )}
          </section>
        )}

        {/* AI ASSISTANT */}
        {activeTab === "ai" && (
          <section className="content-section ai-section">
            <div className="section-heading">
              <div>
                <span className="eyebrow">
                  YOUR PERSONAL FOOD ASSISTANT
                </span>

                <h2>Ask Twiggy Genie</h2>

                <p>
                  Get food recommendations based on your city, dietary
                  preferences, allergens, and budget.
                </p>
              </div>
            </div>

            {/* AI WELCOME AND SUGGESTIONS */}
            {aiMessages.length === 0 && (
              <div className="ai-welcome">
                <div className="ai-welcome-icon">✨</div>

                <h3>What are you craving today?</h3>

                <p>
                  I can help you discover dishes and find combinations
                  within your food budget.
                </p>

                <div className="ai-suggestions">
                  {AI_SUGGESTIONS.map((suggestion) => (
                    <button
                      type="button"
                      key={suggestion.label}
                      onClick={() =>
                        handleSuggestedPrompt(suggestion.prompt)
                      }
                    >
                      <span>{suggestion.icon}</span>
                      {suggestion.label}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* CHAT INTERFACE */}
            <div className="ai-chat-container">
              {aiMessages.length > 0 && (
                <div
                  className="ai-chat-messages"
                  role="log"
                  aria-label="Twiggy Genie conversation"
                  aria-live="polite"
                  aria-relevant="additions"
                  aria-atomic="false"
                >
                  {aiMessages.map((message, index) => (
                    <div
                      key={index}
                      className={`ai-message ${
                        message.role === "user"
                          ? "user-message"
                          : "assistant-message"
                      }`}
                    >
                      <div className="ai-message-avatar">
                        {message.role === "user" ? "👤" : "✨"}
                      </div>

                      <div className="ai-message-content">
                        <span className="ai-message-sender">
                          {message.role === "user"
                            ? "You"
                            : "Twiggy Genie"}
                        </span>

                        {message.role === "assistant" ? (
                          <div className="ai-markdown-content">
                            <ReactMarkdown>{message.content || ""}</ReactMarkdown>
                          </div>
                        ) : (
                          <p>{message.content}</p>
                        )}

                        {message.isError && (
                          <small>
                            Please check your connection and try again.
                          </small>
                        )}
                      </div>
                    </div>
                  ))}

                  {aiLoading && (
                    <div className="ai-message assistant-message">
                      <div className="ai-message-avatar">✨</div>

                      <div className="ai-message-content">
                        <span className="ai-message-sender">
                          Twiggy Genie
                        </span>

                        <p className="ai-typing">
                          Thinking about your food choices...
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* CHAT INPUT */}
              <form
                className="ai-chat-form"
                onSubmit={handleSendAIMessage}
              >
                <input
                  type="text"
                  value={aiInput}
                  onChange={(e) => setAiInput(e.target.value)}
                  placeholder="Ask me about food, dishes or your budget..."
                  maxLength={1000}
                  disabled={aiLoading}
                  aria-label="Your message"
                />

                <button
                  type="button"
                  className={`ai-voice-button ${isHandsFree ? "active" : ""}`}
                  onClick={toggleHandsFree}
                  aria-label={isHandsFree ? "Turn off hands-free listening" : "Turn on hands-free listening"}
                  aria-pressed={isHandsFree}
                  title="Activate continuous voice ordering"
                >
                  {isHandsFree ? "Hands-free: On" : "Hands-free: Off"}
                </button>

                <button
                  type="button"
                  className={`ai-voice-button ${isListening ? "active" : ""}`}
                  onClick={isListening ? stopVoiceInput : startVoiceInput}
                  disabled={aiLoading}
                  aria-label={isListening ? "Microphone on. Stop listening." : "Microphone off. Start voice input."}
                  aria-pressed={isListening}
                  title={isListening ? "Microphone on. Click to turn off." : "Microphone off. Click to turn on."}
                >
                  {isListening ? "Mic: On" : "Mic: Off"}
                </button>

                <button
                  type="button"
                  className={`ai-voice-button ${voiceRepliesEnabled ? "active" : ""}`}
                  onClick={toggleVoiceReplies}
                  aria-pressed={voiceRepliesEnabled}
                  aria-label={voiceRepliesEnabled ? "Voice replies on. Turn off spoken replies." : "Voice replies off. Turn on spoken replies."}
                  title="Toggle spoken AI replies"
                >
                  {voiceRepliesEnabled ? "Voice: On" : "Voice: Off"}
                </button>

                {isSpeaking && (
                  <button
                    type="button"
                    className="ai-voice-button"
                    onClick={stopSpeaking}
                    aria-label="Stop speaking"
                  >
                    Stop
                  </button>
                )}

                <button
                  type="submit"
                  className="primary-button"
                  disabled={aiLoading || !aiInput.trim()}
                >
                  {aiLoading ? "Thinking..." : "Send"}
                </button>
              </form>

              <p className="ai-voice-status" role="status" aria-live="polite" aria-atomic="true">
                {voiceError ||
                  (isListening
                    ? "Microphone is on. Listening for your order."
                    : isSpeaking
                      ? "Twiggy Genie is speaking."
                      : isHandsFree
                      ? "Hands-free mode is active. Waiting for your voice command."
                      : `Microphone is off. Voice replies are ${voiceRepliesEnabled ? "on" : "off"}.`)}
              </p>

              <p className="ai-disclaimer">
                AI-generated recommendations may not always be accurate.
                Always verify allergen information with the restaurant.
                You can ask Twiggy Genie to add dishes to or manage your cart.
                Orders are placed only through the checkout action.
              </p>
            </div>
          </section>
        )}
      </main>

      <footer className="dashboard-footer">
        <p>Twiggy Genie</p>
        <span>Good food. Great mood. Delivered.</span>
      </footer>
    </div>
  );
}

export default App;








