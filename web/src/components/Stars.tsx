"use client";

import { motion } from "motion/react";

type Props = {
  count: number;
  size?: "sm" | "md" | "lg" | "xl";
  foil?: boolean;
  animate?: boolean;
};

const SIZES = { sm: "text-sm", md: "text-lg", lg: "text-3xl", xl: "text-5xl" };

// The model's 0-5 star rating, drawn as five stars that fill in on mount.
export default function Stars({ count, size = "md", foil = false, animate = true }: Props) {
  return (
    <span
      className={`inline-flex gap-[0.12em] leading-none ${SIZES[size]}`}
      role="img"
      aria-label={`${count} out of 5 stars`}
    >
      {Array.from({ length: 5 }, (_, i) => {
        const filled = i < Math.floor(count);
        const half = !filled && i < count;
        return (
          <motion.span
            key={i}
            initial={animate ? { opacity: 0, scale: 0.4, rotate: -30 } : false}
            animate={{ opacity: 1, scale: 1, rotate: 0 }}
            transition={{ delay: animate ? 0.15 + i * 0.07 : 0, type: "spring", stiffness: 380, damping: 18 }}
            className={`relative ${filled ? (foil ? "foil" : "text-gold") : "text-white/12"}`}
            aria-hidden
          >
            ★
            {half && (
              <span className="absolute inset-0 w-1/2 overflow-hidden text-gold">★</span>
            )}
          </motion.span>
        );
      })}
    </span>
  );
}
