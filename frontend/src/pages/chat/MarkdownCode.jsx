import React from 'react';
import ReactMarkdown from 'react-markdown';
import { Prism } from 'react-syntax-highlighter';
import { materialDark } from 'react-syntax-highlighter/dist/esm/styles/prism';


export default function MarkdownCode({ content }) {
  return (
    <ReactMarkdown
      components={{
        code({ className, children, inline, ...props }) {
          const language = className ? className.replace('language-', '') : null;

          return !inline && language ? (
            <Prism
              style={materialDark}
              language={language}
              {...props}
            >
              {children}
            </Prism>
          ) : (
            <code className={className} {...props}>
              {children}
            </code>
          );
        }
      }}
    >
      {content}
    </ReactMarkdown>
  );
}