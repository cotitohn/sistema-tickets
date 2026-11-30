import {
  Children,
  isValidElement,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
  type ReactNode,
  type SelectHTMLAttributes,
} from "react";
import { createPortal } from "react-dom";

type OptionProps = { value?: string | number; children?: ReactNode };

type MenuBox = {
  left: number;
  width: number;
  maxHeight: number;
  top?: number;
  bottom?: number;
};

function optionLabel(children: ReactNode, fallback: string): string {
  if (typeof children === "string" || typeof children === "number") {
    return String(children);
  }
  return fallback;
}

function readOptions(children: ReactNode): { value: string; label: string }[] {
  const options: { value: string; label: string }[] = [];
  Children.forEach(children, (child) => {
    if (!isValidElement<OptionProps>(child)) {
      return;
    }
    const value = String(child.props.value ?? "");
    options.push({ value, label: optionLabel(child.props.children, value) });
  });
  return options;
}

export function SelectInput({
  error,
  children,
  value,
  onChange,
  id,
  disabled,
  "aria-label": ariaLabel,
  "aria-describedby": describedBy,
}: SelectHTMLAttributes<HTMLSelectElement> & { error?: string }) {
  const options = readOptions(children);
  const current = String(value ?? "");
  const selected =
    options.find((option) => option.value === current) ?? options[0];
  const [open, setOpen] = useState(false);
  const [highlight, setHighlight] = useState(0);
  const [box, setBox] = useState<MenuBox | null>(null);
  const rootRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLUListElement>(null);
  const listId = useId();

  useEffect(() => {
    function onPointer(event: MouseEvent) {
      const target = event.target as Node;
      if (
        rootRef.current?.contains(target) ||
        menuRef.current?.contains(target)
      ) {
        return;
      }
      setOpen(false);
    }
    document.addEventListener("mousedown", onPointer);
    return () => document.removeEventListener("mousedown", onPointer);
  }, []);

  useLayoutEffect(() => {
    if (!open) {
      return;
    }
    function place() {
      const button = rootRef.current?.querySelector("button");
      if (!button) {
        return;
      }
      const rect = button.getBoundingClientRect();
      const gap = 6;
      const spaceBelow = window.innerHeight - rect.bottom - gap - 8;
      const spaceAbove = rect.top - gap - 8;
      const openUp = spaceBelow < 160 && spaceAbove > spaceBelow;
      const maxHeight = Math.max(
        96,
        Math.min(256, openUp ? spaceAbove : spaceBelow),
      );
      setBox({
        left: rect.left,
        width: rect.width,
        maxHeight,
        top: openUp ? undefined : rect.bottom + gap,
        bottom: openUp ? window.innerHeight - rect.top + gap : undefined,
      });
    }
    place();
    function onScroll(event: Event) {
      if (menuRef.current?.contains(event.target as Node)) {
        return;
      }
      place();
    }
    window.addEventListener("resize", place);
    window.addEventListener("scroll", onScroll, true);
    return () => {
      window.removeEventListener("resize", place);
      window.removeEventListener("scroll", onScroll, true);
    };
  }, [open]);

  function choose(next: string) {
    setOpen(false);
    const event = {
      target: { value: next },
      currentTarget: { value: next },
    } as ChangeEvent<HTMLSelectElement>;
    onChange?.(event);
  }

  function openList() {
    if (disabled) {
      return;
    }
    const index = options.findIndex((option) => option.value === current);
    setHighlight(index >= 0 ? index : 0);
    setOpen(true);
  }

  function onKey(event: KeyboardEvent<HTMLButtonElement>) {
    if (disabled) {
      return;
    }
    if (!open) {
      if (
        event.key === "ArrowDown" ||
        event.key === "ArrowUp" ||
        event.key === "Enter" ||
        event.key === " "
      ) {
        event.preventDefault();
        openList();
      }
      return;
    }
    if (event.key === "Escape") {
      event.preventDefault();
      setOpen(false);
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setHighlight((index) => Math.min(options.length - 1, index + 1));
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      setHighlight((index) => Math.max(0, index - 1));
      return;
    }
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      const option = options[highlight];
      if (option) {
        choose(option.value);
      }
    }
  }

  return (
    <div ref={rootRef} className="relative min-w-44">
      <button
        id={id}
        type="button"
        disabled={disabled}
        aria-label={ariaLabel}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy ?? (error && id ? `${id}-error` : undefined)}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={open ? `${listId}-${highlight}` : undefined}
        className={`field flex w-full items-center justify-between gap-3 px-4 py-3 text-left ${
          error ? "border-rose-300/70" : ""
        }`}
        onClick={() => (open ? setOpen(false) : openList())}
        onKeyDown={onKey}
      >
        <span>{selected?.label ?? ""}</span>
        <span aria-hidden="true" className="text-cyan-100/80">
          ▾
        </span>
      </button>
      {open && box
        ? createPortal(
            <ul
              ref={menuRef}
              id={listId}
              role="listbox"
              className="glass-menu"
              style={{
                top: box.top,
                bottom: box.bottom,
                left: box.left,
                width: box.width,
                maxHeight: box.maxHeight,
              }}
            >
              {options.map((option, index) => {
                const active = option.value === current;
                return (
                  <li key={`${option.value}-${index}`} role="presentation">
                    <button
                      type="button"
                      role="option"
                      id={`${listId}-${index}`}
                      aria-selected={active}
                      className={`glass-option ${
                        index === highlight || active
                          ? "glass-option-active"
                          : ""
                      }`}
                      onMouseEnter={() => setHighlight(index)}
                      onClick={() => choose(option.value)}
                    >
                      {option.label}
                    </button>
                  </li>
                );
              })}
            </ul>,
            document.body,
          )
        : null}
    </div>
  );
}
