# Biomedical Landscape Analyzer - Frontend

Modern React frontend with glassmorphic dark mode design for the Biomedical Landscape Analyzer.

## 🎨 Design System

- **Glassmorphic Dark Mode**: Apple-inspired frosted glass UI
- **Color Palette**: Deep blues, purples with subtle gradients
- **Typography**: Clean, minimal, highly readable
- **Animations**: Smooth transitions with Framer Motion
- **Responsive**: Works perfectly on all screen sizes

## 🚀 Tech Stack

- **React 18** - Latest React with hooks
- **TypeScript** - Type-safe development
- **Vite** - Lightning-fast build tool
- **TailwindCSS** - Utility-first styling
- **Framer Motion** - Smooth animations
- **React Query** - Smart data fetching
- **Zustand** - Lightweight state management
- **React Router** - Client-side routing
- **Axios** - HTTP client

## 📦 Installation

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

## 🔧 Configuration

The frontend automatically proxies API requests to the FastAPI backend running on `http://localhost:8000`.

Vite dev server runs on: `http://localhost:3000`

## 📁 Project Structure

```
src/
├── components/       # Reusable UI components
│   ├── Layout.tsx           # App layout with nav
│   ├── SessionIndicator.tsx # Session status
│   └── ChatPanel.tsx        # Floating chat
├── pages/           # Page components
│   ├── Welcome.tsx          # Landing page
│   ├── Research.tsx         # Research setup wizard
│   ├── Search.tsx           # Literature search
│   ├── Results.tsx          # Search results
│   └── NotFound.tsx         # 404 page
├── services/        # API integration
│   └── api.ts               # API client
├── store/           # State management
│   └── index.ts             # Zustand store
├── types/           # TypeScript types
│   └── index.ts             # Type definitions
├── styles/          # Global styles
│   └── index.css            # Tailwind + custom CSS
├── App.tsx          # Main app component
└── main.tsx         # Entry point
```

## 🎯 Key Features

### Glassmorphic Components

All components use the glassmorphic design system:

```tsx
// Glass card
<div className="glass-card">Content</div>

// Glass button
<button className="glass-button">Click me</button>

// Glass button (primary)
<button className="glass-button-primary">Primary</button>

// Glass input
<input className="glass-input" />
```

### Pages

1. **Welcome** - Stunning landing page with animated gradients
2. **Research** - Step-by-step PICO wizard with expert advisory
3. **Search** - PubMed search configuration with smart suggestions
4. **Results** - Paper management with inclusion/exclusion decisions

### State Management

Uses Zustand for lightweight, persistent state:

```tsx
const { currentSession, setCurrentSession } = useAppStore();
```

### API Integration

Type-safe API client with automatic retries:

```tsx
import { api } from '@/services/api';

// Create session
const session = await api.createSession(title, description);

// Search PubMed
await api.searchPubMed(sessionId, criteria);

// Get papers
const papers = await api.getPapers(sessionId);
```

## 🎨 Styling

### Custom Utilities

```css
/* Glass effect */
.glass-effect { backdrop-filter: blur(16px); }

/* Text gradient */
.text-gradient { /* primary to purple gradient */ }

/* Animations */
.animate-fade-in
.animate-slide-up
.animate-scale-in
```

### Color Palette

- Background: `#0a0e1a`
- Surface: `#111827`
- Primary: `#0ea5e9` (blue)
- Accent: `#a855f7` (purple)
- Text: `#f9fafb`
- Muted: `#9ca3af`

## 🔌 API Routes

All API calls are proxied through Vite to avoid CORS issues:

```
Frontend              Backend
/api/*          →    http://localhost:8000/api/*
/chat/*         →    http://localhost:8000/chat/*
/health         →    http://localhost:8000/health
```

## 🚀 Development

```bash
# Run dev server with hot reload
npm run dev

# Type check
npx tsc --noEmit

# Lint
npm run lint
```

## 📱 Responsive Design

- Mobile-first approach
- Collapsible navigation on mobile
- Optimized touch targets
- Readable on all screen sizes

## ✨ Animations

Smooth page transitions and micro-interactions:

- Page transitions: fade + slide
- Card hover effects: lift + glow
- Button interactions: scale
- Loading states: shimmer

## 🎯 Performance

- Code splitting with React Router
- Lazy loading of images
- Optimized re-renders with React Query
- Memoized components where needed

## 🔒 Type Safety

Full TypeScript coverage with:

- API response types
- Component prop types
- State types
- Custom hook types

## 📚 Learn More

- [Vite Documentation](https://vitejs.dev/)
- [React Documentation](https://react.dev/)
- [TailwindCSS](https://tailwindcss.com/)
- [Framer Motion](https://www.framer.com/motion/)
- [React Query](https://tanstack.com/query)

---

Built with ❤️ for researchers
