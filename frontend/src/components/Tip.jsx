import { useRef, useState } from "react";

/**
 * A small note that appears next to a mark in a chart.
 * Put `box` on a wrapper with class "tip-box", `tip` inside it, and spread `about(text)` on each mark.
 */
export function useTip() {
  const box = useRef(null);
  const [note, setNote] = useState(null);
  const about = (text) => {
    const show = (event) => {
      const mark = event.currentTarget.getBoundingClientRect();
      const frame = box.current.getBoundingClientRect();
      const { scrollLeft, scrollTop } = box.current;
      const x = Math.min(Math.max(mark.left + mark.width / 2 - frame.left, 90), Math.max(90, frame.width - 90));
      setNote({ text, x: x + scrollLeft, y: mark.top - frame.top + scrollTop });
    };
    const hide = () => setNote(null);
    return { onPointerEnter: show, onPointerLeave: hide, onFocus: show, onBlur: hide };
  };
  const tip = note && (
    <div className="tip" role="status" style={{ left: note.x, top: note.y }}>
      {note.text}
    </div>
  );
  return { box, tip, about };
}
