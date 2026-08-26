const API_BASE_URL = 'http://localhost:8000';

// Function to build headers
const buildHeaders = (customHeaders = {}) => ({
  'Content-Type': 'application/json',
  'Authorization': `Bearer ${localStorage.getItem('token')}`,
  ...customHeaders,
});

// Generic API request handler
const apiRequest = async (url, options = {}) => {
  const response = await fetch(`${API_BASE_URL}${url}`, {
    ...options,
    headers: buildHeaders(options.headers)
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.detail || 'API request failed');
  }
  return response;
};


// AUTH HELPERS 
export const login = async ({ email, password }) => {
  // Notice: no need for token header here because you’re logging in.
  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.detail || 'Login failed');
  }
  return response.json();
};

export const register = async ({ email, password }) => {
  const response = await fetch(`${API_BASE_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.detail || 'Registration failed');
  }
  return response.json();
};

export const resetPassword = async ({ email, token, newPassword }) => {
  console.log("in resetPassword");
  const response = await apiRequest(`/auth/reset-password`, {
    method: 'POST',
    body: JSON.stringify({ email, token, new_password: newPassword }),
  });
  return response.json();
};

export const forgotPasswordRequest = async (email) => {
  console.log("in forgotPasswordRequest");
  const response = await apiRequest(`/auth/reset-password-req`, {
    method: 'POST',
    headers: {
      "Content-Type": "application/json",
      "Authorization": ""
    },
    body: JSON.stringify({ email }),
  });
  return response.json();
};

export const verifyEmail = async ({ token, email }) => {
  console.log("in verifyEmail");
  const url =
    `${API_BASE_URL}/auth/verify-email` +
    `?_token=${encodeURIComponent(token)}` +
    `&email=${encodeURIComponent(email)}`;

  const response = await fetch(url, { method: "GET" });
  const data = await response.json();

  if (!response.ok) {
    // pull out the real Pydantic error
    const msg =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map(e => `${e.loc.join(".")}: ${e.msg}`).join("\n")
          : JSON.stringify(data.detail);
    throw new Error(msg || "Verification failed");
  }

  return data;
};


// CHAT HELPERS 

// Get conversation history
export const getConversationHistory = async (conversationId) => {
  const response = await apiRequest(`/api/chat/${conversationId}`, {
    method: 'GET',
  });
  return response.json();
};

// Send a chat message and stream a response
export const postChatMessage = async (requestBody) => {
  const response = await apiRequest(`/api/chat?stream=true`, {
    method: 'POST',
    body: JSON.stringify(requestBody),
  });
  return response;
};

// Function to delete account
export const deleteAccount = async (email, password) => {
  const response = await apiRequest(`/auth/delete-account`, {
    method: 'DELETE',
    body: JSON.stringify({ email, password }),
  });
  return response.json();
};

// Function to delete all chats
export const deleteAllChats = async () => {
  const response = await apiRequest(`/api/chat/delete/all`, {
    method: 'DELETE',
  });
  try {
    return await response.json();
  } catch (error) {
    return {};
  }
};

// SIDEBAR HELPERS 
// Get chat metadata for listing chats
export const getChatMetadata = async () => {
  const response = await apiRequest(`/api/chat/metadata`, {
    method: 'GET',
  });
  return response.json();
};

// Get detailed metadata for a specific chat
export const getChatDetails = async (chatId) => {
  const response = await apiRequest(`/api/chat/metadata/${chatId}`, {
    method: 'GET',
  });
  return response.json();
};

export const updateChatMetadata = async (chatId, formData) => {
  const response = await apiRequest(`/api/chat/metadata/${chatId}`, {
    method: 'PUT',
    body: JSON.stringify(formData),
  });
  return response.json();
};

// Delete a specific chat
export const deleteChat = async (chatId) => {
  const response = await apiRequest(`/api/chat/delete/${chatId}`, {
    method: 'DELETE',
  });
  try {
    return await response.json();
  } catch (error) {
    return {};
  }
};