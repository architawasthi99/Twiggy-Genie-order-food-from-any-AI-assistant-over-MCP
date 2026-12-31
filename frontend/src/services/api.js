
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

// --------------------------------------------------
// CENTRAL API REQUEST HANDLER
// --------------------------------------------------

export const apiRequest = async (endpoint, options = {}) => {
  const token = localStorage.getItem("access_token");

  const headers = {
    ...options.headers,
  };

  if (!(options.body instanceof FormData) && options.body) {
    headers["Content-Type"] = "application/json";
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      typeof data.detail === "string"
        ? data.detail
        : data.detail?.message ||
          data.message ||
          "Something went wrong";

    throw new Error(message);
  }

  return data;
};

// --------------------------------------------------
// AUTHENTICATION
// --------------------------------------------------

export const loginUser = async (email, password) => {
  const data = await apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });

  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("user", JSON.stringify(data.user));

  return data;
};

export const registerUser = async (userData) => {
  const data = await apiRequest("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(userData),
  });

  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("user", JSON.stringify(data.user));

  return data;
};
export const loginWithPhone = async (firebaseIdToken) => {
  const data = await apiRequest("/api/auth/firebase", {
    method: "POST",
    body: JSON.stringify({ id_token: firebaseIdToken }),
  });

  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("user", JSON.stringify(data.user));

  return data;
};

export const loginWithGoogle = async (googleIdToken) => {
  const data = await apiRequest("/api/auth/google", {
    method: "POST",
    body: JSON.stringify({ id_token: googleIdToken }),
  });

  localStorage.setItem("access_token", data.access_token);
  localStorage.setItem("user", JSON.stringify(data.user));

  return data;
};

export const getStoredUser = () => {
  try {
    const user = localStorage.getItem("user");
    return user ? JSON.parse(user) : null;
  } catch {
    return null;
  }
};

export const logoutUser = () => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
};

// --------------------------------------------------
// USER PROFILE
// --------------------------------------------------

export const getProfile = () => {
  return apiRequest("/api/auth/me");
};

export const updateProfile = (profileData) => {
  return apiRequest("/api/auth/me", {
    method: "PUT",
    body: JSON.stringify(profileData),
  });
};

// --------------------------------------------------
// RESTAURANTS
// --------------------------------------------------

export const getRestaurants = (params = {}) => {
  const query = new URLSearchParams(params).toString();

  return apiRequest(
    `/api/restaurants/${query ? `?${query}` : ""}`
  );
};

// --------------------------------------------------
// RESTAURANT MENU
// --------------------------------------------------

export const getRestaurantMenu = (restaurantId, params = {}) => {
  const query = new URLSearchParams(params).toString();

  return apiRequest(
    `/api/restaurants/${restaurantId}/menu${query ? `?${query}` : ""}`
  );
};

// --------------------------------------------------
// CART OPERATIONS
// --------------------------------------------------

export const getCart = () => {
  return apiRequest("/api/cart");
};

export const addToCart = (dishId, quantity = 1) => {
  return apiRequest("/api/cart/items", {
    method: "POST",
    body: JSON.stringify({
      dish_id: dishId,
      quantity,
    }),
  });
};

export const updateCartItem = (itemId, quantity) => {
  return apiRequest(`/api/cart/items/${itemId}`, {
    method: "PUT",
    body: JSON.stringify({ quantity }),
  });
};

export const removeCartItem = (itemId) => {
  return apiRequest(`/api/cart/items/${itemId}`, {
    method: "DELETE",
  });
};

export const clearCart = () => {
  return apiRequest("/api/cart", {
    method: "DELETE",
  });
};

// --------------------------------------------------
// ORDER MANAGEMENT
// --------------------------------------------------

// Generate a secure order preview
export const previewOrder = (deliveryAddress) => {
  return apiRequest("/api/orders/preview", {
    method: "POST",
    body: JSON.stringify({ delivery_address: deliveryAddress }),
  });
};

// Confirm and place an order using its preview token
export const confirmOrder = (confirmationId, additionalConsent = false) => {
  return apiRequest("/api/orders/confirm", {
    method: "POST",
    body: JSON.stringify({
      confirmation_id: confirmationId,
      user_confirmed: true,
      additional_consent: additionalConsent,
    }),
  });
};

// Get user's order history
export const getOrders = (params = {}) => {
  const query = new URLSearchParams(params).toString();

  return apiRequest(
    `/api/orders/${query ? `?${query}` : ""}`
  );
};

// Get individual order details
export const getOrder = (orderId) => {
  return apiRequest(`/api/orders/${orderId}`);
};

// Track order status
export const trackOrder = (orderId) => {
  return apiRequest(`/api/orders/${orderId}/track`);
};

// Cancel an order
export const cancelOrder = (orderId) => {
  return apiRequest(`/api/orders/${orderId}/cancel`, {
    method: "POST",
  });
};

// Simulate order status progression (demo/testing)
export const simulateOrderStatus = (orderId) => {
  return apiRequest(`/api/orders/${orderId}/simulate-status`, {
    method: "POST",
  });
};

// --------------------------------------------------
// AI FOOD ASSISTANT
// --------------------------------------------------

export const chatWithAI = (message, history = []) => {
  return apiRequest("/api/ai/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      history,
    }),
  });
};

// --------------------------------------------------
// ADDRESS GEOCODING
// --------------------------------------------------

export const searchAddressSuggestions = async (query, signal) => {
  return apiRequest(`/api/geocode?q=${encodeURIComponent(query)}`, {
    signal,
  });
};
