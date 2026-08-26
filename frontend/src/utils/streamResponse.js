export async function handleStreamResponse(reader, onUpdate) {
    const decoder = new TextDecoder('utf-8');
    let done = false;
    let visibleText = '';
    let jsonBuffer = '';
    let jsonLevel = 0;
    let inJson = false;
    let followUpQuestions = [];
    let jobRecommendations = [];
    let newConversationId = null;
  
    while (!done) {
      const { value, done: doneReading } = await reader.read();
      done = doneReading;
      if (value) {
        const chunk = decoder.decode(value);
        const responses = chunk.split('\n\n').filter(event => event.trim() !== "");
        for (const response of responses) {
          let parsedResponse;
          try {
            parsedResponse = JSON.parse(response);
          } catch (error) {
            continue;
          }

          if (parsedResponse.conversation_id && !newConversationId) {
            newConversationId = parsedResponse.conversation_id;
          }

          if (parsedResponse.follow_ups && Array.isArray(parsedResponse.follow_ups)) {
            followUpQuestions = parsedResponse.follow_ups;
          }
          if (parsedResponse.job_recommendation && Array.isArray(parsedResponse.job_recommendation)) {
            jobRecommendations = parsedResponse.job_recommendation;
          }
          if (parsedResponse.content) {
            const content = parsedResponse.content;
            for (let i = 0; i < content.length; i++) {
              const char = content[i];
              if (char === '{') {
                if (jsonLevel === 0) inJson = true;
                jsonLevel++;
                jsonBuffer += char;
              } else if (char === '}' && jsonLevel > 0) {
                jsonBuffer += char;
                jsonLevel--;
                if (jsonLevel === 0) {
                  inJson = false;
                  try {
                    const jsonData = JSON.parse(jsonBuffer);
                    if (jsonData.follow_ups && Array.isArray(jsonData.follow_ups)) {
                      followUpQuestions = jsonData.follow_ups;
                    }
                    if (jsonData.job_recommendations && Array.isArray(jsonData.job_recommendations)) {
                      jobRecommendations = jsonData.job_recommendations;
                    } else if (jsonData.job_recommendation && Array.isArray(jsonData.job_recommendation)) {
                      jobRecommendations = jsonData.job_recommendation;
                    }
                  } catch (e) {
                    console.error("failed to parse JSON:", e);
                  }
                  jsonBuffer = '';
                }
              } else if (inJson) {
                jsonBuffer += char;
              } else {
                visibleText += char;
              }
            }
            onUpdate(visibleText, followUpQuestions, jobRecommendations, newConversationId);
          }
        }
      }
    }
  }