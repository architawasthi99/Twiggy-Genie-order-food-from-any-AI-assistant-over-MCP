import { initializeApp, getApps } from "firebase/app";
import {
  getAuth,
  RecaptchaVerifier,
  signInWithPhoneNumber,
} from "firebase/auth";

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};

const requiredConfig = [
  "apiKey",
  "authDomain",
  "projectId",
  "appId",
];

const missingConfig = requiredConfig.filter(
  (key) => !firebaseConfig[key]
);

if (missingConfig.length) {
  throw new Error(
    `Missing Firebase configuration: ${missingConfig.join(", ")}`
  );
}

const firebaseApp = getApps().length
  ? getApps()[0]
  : initializeApp(firebaseConfig);

export const firebaseAuth = getAuth(firebaseApp);

export const setupRecaptcha = (containerId) => {
  return new RecaptchaVerifier(firebaseAuth, containerId, {
    size: "normal",
    callback: () => {
      console.log("reCAPTCHA verification completed.");
    },
    "expired-callback": () => {
      console.warn("reCAPTCHA expired. Please verify again.");
    },
  });
};

export const sendPhoneOtp = async (phoneNumber, recaptchaVerifier) => {
  return signInWithPhoneNumber(
    firebaseAuth,
    phoneNumber,
    recaptchaVerifier
  );
};
