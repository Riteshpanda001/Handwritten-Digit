# Handwritten Digit Recognition System - Frontend

Modern React 19 single-page application built with Vite 8 for real-time handwritten digit classification, multi-model algorithm comparison, handwriting quality evaluation, and prediction history.

## Tech Stack
- **Framework:** React 19 + Vite 8
- **Routing:** React Router v7
- **Pipeline Visualizer:** @xyflow/react
- **Icons:** Lucide React
- **Styling:** Custom CSS with Glassmorphism, CSS Variables, and Flexbox/Grid

## Environment Variables
Create a `.env` file based on `.env.example`:
```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
```
For production (e.g. Vercel):
```env
VITE_API_BASE_URL=https://handwritten-digit-fwch.onrender.com/api/v1
```

## Available Scripts
- `npm run dev`: Launch Vite local dev server with HMR.
- `npm run build`: Compile and bundle production assets to `dist/`.
- `npm run lint`: Run ESLint across the codebase.
- `npm run preview`: Preview the production build locally.
