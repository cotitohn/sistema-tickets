import {
  Children,
  isValidElement,
  useEffect,
  useId,
  useRef,
  useState,
  type ChangeEvent,
  type KeyboardEvent,
  type ReactNode,
  type SelectHTMLAttributes,
} from "react";

type OptionProps = { value?: string | number; children?: ReactNode };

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
  const rootRef = useRef<HTMLDivElement>(null);
  const listId = useId();

  useEffect(() => {
    function onPointer(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onPointer);
    return () => document.removeEventListener("mousedown", onPointer);
  }, []);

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
      {open ? (
        <ul id={listId} role="listbox" className="glass-menu">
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
                    index === highlight || active ? "glass-option-active" : ""
                  }`}
                  onMouseEnter={() => setHighlight(index)}
                  onClick={() => choose(option.value)}
                >
                  {option.label}
                </button>
              </li>
            );
          })}
        </ul>
      ) : null}
    </div>
  );
}
