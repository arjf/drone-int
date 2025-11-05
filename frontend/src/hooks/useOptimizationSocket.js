"use client";

import { useState, useEffect, useRef, useCallback } from "react";

/**
 * Custom hook to manage WebSocket connection for optimization requests
 *
 * @param {Function} onPathsReceived - Callback when paths are received from backend
 * @returns {Object} - { status, error, runOptimization }
 */
export function useOptimizationSocket(onPathsReceived) {
  const [status, setStatus] = useState("idle"); // 'idle', 'processing', 'complete', 'error'
  const [error, setError] = useState(null);
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);

  // WebSocket URL
  const WS_URL = "ws://localhost:8000/ws/optimize";

  // Initialize WebSocket connection
  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return; // Already connected
    }

    try {
      const ws = new WebSocket(WS_URL);

      ws.onopen = () => {
        console.log("WebSocket connected");
        setError(null);
      };

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          console.log("Received message:", message);

          if (message.status === "processing") {
            setStatus("processing");
            setError(null);
          } else if (message.status === "complete") {
            setStatus("complete");
            setError(null);

            // Pass the paths data to the callback
            if (message.data && message.data.paths) {
              onPathsReceived(message.data.paths);
            }

            // Reset to idle after a short delay
            setTimeout(() => {
              setStatus("idle");
            }, 2000);
          } else if (message.status === "error") {
            setStatus("error");
            setError(message.message || "Unknown error occurred");

            // Reset to idle after a delay
            setTimeout(() => {
              setStatus("idle");
            }, 3000);
          }
        } catch (err) {
          console.error("Error parsing WebSocket message:", err);
          setError("Failed to parse server response");
          setStatus("error");
        }
      };

      ws.onerror = (event) => {
        console.error("WebSocket error:", event);
        setError("Connection error. Please check if the backend is running.");
        setStatus("error");
      };

      ws.onclose = () => {
        console.log("WebSocket disconnected");
        wsRef.current = null;

        // Attempt to reconnect after 3 seconds
        reconnectTimeoutRef.current = setTimeout(() => {
          console.log("Attempting to reconnect...");
          connect();
        }, 3000);
      };

      wsRef.current = ws;
    } catch (err) {
      console.error("Error creating WebSocket:", err);
      setError("Failed to connect to optimization service");
      setStatus("error");
    }
  }, [onPathsReceived]);

  // Initialize connection on mount
  useEffect(() => {
    connect();

    // Cleanup on unmount
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [connect]);

  // Function to run optimization
  const runOptimization = useCallback(
    (payload) => {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        setError("WebSocket is not connected. Please wait...");
        setStatus("error");

        // Try to reconnect
        connect();
        return;
      }

    try {
      // Send the optimization request
      wsRef.current.send(JSON.stringify(payload));
      console.log("Sent optimization request:", payload);
    } catch (err) {
      console.error("Error sending optimization request:", err);
      setError("Failed to send request");
      setStatus("error");
    }
  }, [connect]);

  return {
    status,
    error,
    runOptimization,
  };
}
