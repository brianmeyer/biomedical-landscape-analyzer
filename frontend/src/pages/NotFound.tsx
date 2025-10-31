/**
 * 404 Not Found Page
 */

import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { FiHome } from 'react-icons/fi';

export default function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="text-center space-y-6"
      >
        <h1 className="text-9xl font-bold text-gradient">404</h1>
        <h2 className="text-3xl font-semibold text-dark-text">Page Not Found</h2>
        <p className="text-dark-muted max-w-md mx-auto">
          The page you're looking for doesn't exist or has been moved.
        </p>
        <Link to="/" className="glass-button-primary inline-flex items-center space-x-2">
          <FiHome />
          <span>Back to Home</span>
        </Link>
      </motion.div>
    </div>
  );
}
