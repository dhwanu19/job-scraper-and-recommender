// components/TypingText.jsx
import React, { useState, useEffect } from 'react';

// This component is responsible for rendering a typing effect for the text
const TypingText = ({ text, speed = 100, className = '' }) => {
  const [displayedText, setDisplayedText] = useState('');

  useEffect(() => {
    let i = 0;
    const interval = setInterval(() => {
      setDisplayedText(text.slice(0, i + 1));
      i++;
      if (i === text.length) clearInterval(interval);
    }, speed);
    return () => clearInterval(interval);
  }, [text, speed]);

  return <h1 className={`text-4xl font-bold text-[#02362d] font-[Helvetica] mb-8 ${className}`}>{displayedText}</h1>;
};

export default TypingText;
