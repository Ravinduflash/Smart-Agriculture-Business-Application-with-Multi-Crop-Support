import { initializeApp } from 'firebase/app';
import { getFirestore } from 'firebase/firestore';
import { getAuth } from 'firebase/auth';
import { getAnalytics } from 'firebase/analytics';

// Firebase configuration for Smart Agriculture System
// Project: sas-web-app-e7cc5
// Database: (default)
const firebaseConfig = {
  apiKey: process.env.REACT_APP_FIREBASE_API_KEY || "YOUR_FIREBASE_API_KEY",
  authDomain: "sas-web-app-e7cc5.firebaseapp.com",
  databaseURL: "https://sas-web-app-e7cc5-default-rtdb.asia-southeast1.firebasedatabase.app",
  projectId: "sas-web-app-e7cc5",
  storageBucket: "sas-web-app-e7cc5.firebasestorage.app",
  messagingSenderId: "1072927979193",
  appId: "1:1072927979193:web:7f5be918d06db67c944d68",
  measurementId: "G-XK0LQHN7QS"
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);

// Initialize Firestore with default database
export const db = getFirestore(app);

// Initialize Firebase Authentication
export const auth = getAuth(app);

// Initialize Analytics (optional, for production)
let analytics;
if (typeof window !== 'undefined') {
  analytics = getAnalytics(app);
}

export { analytics };
export default app;
