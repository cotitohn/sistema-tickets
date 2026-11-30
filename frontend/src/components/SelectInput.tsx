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

type Choice = { value: string; label: string };

function optionLabel(children: ReactNode, fallback: string): string {
  if (typeof children === "string" || typeof children === "number") {
    return String(children);
  }
  if (Array.isArray(children)) {
    const text = children
      .map((part) => {
        if (typeof part === "string" || typeof part === "number") {
          return String(part);
        }
        return "";
      })
      .join("");
    return text || fallback;
  }
  return fallback;
}

function readOptions(children: ReactNode): Choice[] {
  const options: Choice[] = [];
  Children.forEach(children, (child) => {
    if (!isValidElement<OptionProps>(child)) {
      return;
    }
    const value = String(child.props.value ?? "");
    options.push({ value, label: optionLabel(child.props.children, value) });
  });
  return options;
}

function fold(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLocaleLowerCase("es");
}

export function SelectInput({
  error,
  children,
  value,
  onChange,
  id,
  disabled,
  searchable = false,
  placeholder,
  emptyText,
  "aria-label": ariaLabel,
  "aria-describedby": describedBy,
}: SelectHTMLAttributes<HTMLSelectElement> & {
  error?: string;
  searchable?: boolean;
  emptyText?: string;
  placeholder?: string;
}) {
  const options = readOptions(children);
  const current = String(value ?? "");
  const selected =
    options.find((option) => option.value === current) ?? options[0];
  const [open, setOpen] = useState(false);
  const [highlight, setHighlight] = useState(0);
  const [query, setQuery] = useState("");
  const [box, setBox] = useState<MenuBox | null>(null);
  const rootRef = useRef<HTMLDivElement>(null);
  const menuRef = useRef<HTMLUListElement>(null);
  const listId = useId();
  const described =
    describedBy ?? (error && id ? `${id}-error` : undefined);
  const pool = searchable
    ? options.filter((option) => option.value !== "")
    : options;
  const needle = fold(query.trim());
  const visible =
    searchable && needle
      ? pool.filter((option) => fold(option.label).includes(needle))
      : pool;
  const shown = open ? query : selected?.value ? (selected?.label ?? "") : "";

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
      setQuery("");
    }
    document.addEventListener("mousedown", onPointer);
    return () => document.removeEventListener("mousedown", onPointer);
  }, []);

  useEffect(() => {
    setHighlight(0);
  }, [query]);

  useEffect(() => {
    if (!open) {
      return;
    }
    const active = menuRef.current?.querySelector('[data-active="true"]');
    if (active instanceof HTMLElement) {
      active.scrollIntoView({ block: "nearest" });
    }
  }, [open, highlight, visible.length]);

  useLayoutEffect(() => {
    if (!open) {
      return;
    }
    function place() {
      const field = rootRef.current?.querySelector("[data-select-field]");
      if (!(field instanceof HTMLElement)) {
        return;
      }
      const rect = field.getBoundingClientRect();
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

  function emit(next: string) {
    const event = {
      target: { value: next },
      currentTarget: { value: next },
    } as ChangeEvent<HTMLSelectElement>;
    onChange?.(event);
  }

  function choose(next: string) {
    setOpen(false);
    setQuery("");
    emit(next);
  }

  function openList() {
    if (disabled) {
      return;
    }
    const index = visible.findIndex((option) => option.value === current);
    setHighlight(index >= 0 ? index : 0);
    setOpen(true);
  }

  function onSearch(next: string) {
    setQuery(next);
    setOpen(true);
    const match = options.find((option) => option.value === current);
    if (!match || fold(next) !== fold(match.label)) {
      if (current !== "") {
        emit("");
      }
    }
  }

  function onKey(event: KeyboardEvent<HTMLButtonElement | HTMLInputElement>) {
    if (disabled) {
      return;
    }
    if (!open) {
      if (
        event.key === "ArrowDown" ||
        event.key === "ArrowUp" ||
        (!searchable && (event.key === "Enter" || event.key === " "))
      ) {
        event.preventDefault();
        openList();
      }
      return;
    }
    if (event.key === "Escape") {
      event.preventDefault();
      setOpen(false);
      setQuery("");
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setHighlight((index) => Math.min(visible.length - 1, index + 1));
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      setHighlight((index) => Math.max(0, index - 1));
      return;
    }
    if (event.key === "Enter" || (!searchable && event.key === " ")) {
      event.preventDefault();
      const option = visible[highlight];
      if (option) {
        choose(option.value);
      }
    }
  }

  const menu =
    open && box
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
            onMouseDown={(event) => event.preventDefault()}
          >
            {visible.length === 0 ? (
              <li className="glass-option text-cyan-50/70">{emptyText}</li>
            ) : (
              visible.map((option, index) => {
                const active = option.value === current;
                return (
                  <li key={`${option.value}-${index}`} role="presentation">
                    <button
                      type="button"
                      role="option"
                      id={`${listId}-${index}`}
                      data-active={index === highlight ? "true" : "false"}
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
              })
            )}
          </ul>,
          document.body,
        )
      : null;

  if (searchable) {
    return (
      <div ref={rootRef} className="relative min-w-44">
        <input
          id={id}
          type="text"
          data-select-field=""
          disabled={disabled}
          role="combobox"
          aria-label={ariaLabel}
          aria-invalid={error ? true : undefined}
          aria-describedby={described}
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={open ? `${listId}-${highlight}` : undefined}
          placeholder={placeholder}
          autoComplete="off"
          value={shown}
          className={`field w-full px-4 py-3 pr-10 ${
            error ? "border-rose-300/70" : ""
          }`}
          onChange={(event) => onSearch(event.target.value)}
          onFocus={() => openList()}
          onKeyDown={onKey}
        />
        <button
          type="button"
          tabIndex={-1}
          disabled={disabled}
          aria-label={placeholder}
          className="absolute top-1/2 right-3 -translate-y-1/2 text-cyan-100/80"
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => {
            if (open) {
              setOpen(false);
              setQuery("");
              return;
            }
            openList();
          }}
        >
          ▾
        </button>
        {menu}
      </div>
    );
  }

  return (
    <div ref={rootRef} className="relative min-w-44">
      <button
        id={id}
        type="button"
        data-select-field=""
        disabled={disabled}
        aria-label={ariaLabel}
        aria-invalid={error ? true : undefined}
        aria-describedby={described}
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
      {menu}
    </div>
  );
}
