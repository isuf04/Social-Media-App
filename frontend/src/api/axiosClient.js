import axios from "axios";

// Single axios instance for the whole app. Later phases attach the JWT
// interceptor here, so authentication logic lives in exactly one place.
const axiosClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api",
});

export default axiosClient;
