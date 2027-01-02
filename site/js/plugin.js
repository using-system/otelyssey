// The tide comes in when the visitor reaches it.
import { calm } from "./common.js";

const tides = document.querySelectorAll(".tide");
if (tides.length && !calm.matches) {
  const watch = new IntersectionObserver(
    (entries) => {
      for (const { isIntersecting, target } of entries) {
        if (!isIntersecting) continue;
        target.classList.add("risen");
        watch.unobserve(target);
      }
    },
    { threshold: 0.4 },
  );
  for (const tide of tides) {
    tide.style.setProperty("--rise", `${Number(tide.dataset.rise)}px`);
    tide.classList.add("waiting");
    watch.observe(tide);
  }
}
