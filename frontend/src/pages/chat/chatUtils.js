
/**
 * Safely extracts JSON from a string, which returns
 * both the parsed JSON if there is any and a clean string without the JSON chunk.
 */
export const extractJsonObject = (text) => {
    if (!text || typeof text !== 'string') return { json: null, cleanText: text || '' };
    
    let startIndex = text.indexOf('{');
    if (startIndex === -1) return { json: null, cleanText: text };
  
    let level = 0;
    let inString = false;
    let escaped = false;
  
    for (let i = startIndex; i < text.length; i++) {
      const char = text[i];
  
      if (escaped) {
        escaped = false;
        continue;
      }
      if (char === '\\') {
        escaped = true;
        continue;
      }
      if (char === '"' && !escaped) {
        inString = !inString;
        continue;
      }
      if (inString) continue;
  
      if (char === '{') {
        level++;
      } else if (char === '}') {
        level--;
        if (level === 0) {
          try {
            const jsonStr = text.substring(startIndex, i + 1);
            const jsonObj = JSON.parse(jsonStr);
            const cleanText = text.substring(0, startIndex).trim() + text.substring(i + 1).trim();
            return { json: jsonObj, cleanText, jsonStr };
          } catch (e) {
            console.log("JSON parsing error:", e);
            startIndex = text.indexOf('{', i + 1);
            if (startIndex === -1) return { json: null, cleanText: text };
            i = startIndex - 1; 
            level = 0;
          }
        }
      }
    }
  
    return { json: null, cleanText: text };
  };
  
/**
 * Takes a message and returns an object containing:
 * - role
 * - cleaned text
 * - followUps
 * - jobRecommendations
 */
export const processMessage = (msg) => {
if (!msg || typeof msg !== 'object') {
    return {
    role: 'assistant',
    text: 'Error processing message',
    followUps: [],
    jobRecommendations: [],
    };
}

let followUps = [];
let jobRecommendations = [];
let cleanedText = msg.content || '';

// Only do JSON extraction if it's an assistant message
if (msg.role === 'assistant') {
    const result = extractJsonObject(msg.content);
    if (result.json) {
    cleanedText = result.cleanText || msg.content;

    if (result.json.job_recommendations && Array.isArray(result.json.job_recommendations)) {
        jobRecommendations = result.json.job_recommendations;
    } else if (result.json.job_recommendation && Array.isArray(result.json.job_recommendation)) {
        jobRecommendations = result.json.job_recommendation;
    }

    if (result.json.follow_ups && Array.isArray(result.json.follow_ups)) {
        followUps = result.json.follow_ups;
    }
    }
}

return {
    role: msg.role,
    text: cleanedText,
    followUps: followUps,
    jobRecommendations: jobRecommendations,
};
};