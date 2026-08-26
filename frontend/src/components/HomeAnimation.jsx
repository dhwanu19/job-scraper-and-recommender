import Typed from "typed.js";
import { useEffect, useRef } from "react";
// Animation at Home Page
function HomeAnimation() {
  const el = useRef(null);  
  useEffect(() => {
    const typed = new Typed(el.current, {
      strings: ["Jobs. Careers. Pathways"], 
      startDelay: 250,
      typeSpeed: 80,
      backSpeed: 50,
      backDelay: 200,
      smartBackspace: true,
      loop: true
    });
    return () => {
      typed.destroy();
    };
  }, []);
  return <span ref={el}></span>
}
export default HomeAnimation;