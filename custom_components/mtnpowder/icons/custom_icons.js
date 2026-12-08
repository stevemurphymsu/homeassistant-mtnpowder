const liftPaths = {
  chairlift:
    "M2 3h20v1.5H2zM11 4h2v4h-2zM5 8h14v5a7 7 0 0 1-14 0zm2 2v3a5 5 0 0 0 10 0v-3zM4 15h16v1.5H4z",
  gondola:
    "M2 3h20v1.5H2zM11 4h2v3h5v8a5 5 0 0 1-5 5h-2a5 5 0 0 1-5-5V7h5zm-3 5v6h8V9z",
};

const trailDifficultyPaths = {
  easy: "M32 8a24 24 0 1 1 0 48a24 24 0 1 1 0-48z",
  intermediate:
    "M12 10h40a3 3 0 0 1 3 3v38a3 3 0 0 1-3 3H12a3 3 0 0 1-3-3V13a3 3 0 0 1 3-3z",
  expert: "M32 7 56 32 32 57 8 32z",
  extreme: "M21 8 34 32 21 56 8 32z M43 8 56 32 43 56 30 32z",
  park: "M32 16a24 16 0 1 1 0 32a24 16 0 1 1 0-32z",
  unknown:
    "M19 23c0-10 5-16 13-16s13 5 13 13c0 7-4 10-9 14-3 2-4 5-4 8h-8c0-6 2-9 7-13 4-3 6-5 6-8 0-4-3-7-8-7s-8 3-8 9z M28 48h8v8h-8z",
};

const trailDifficultyColors = {
  easy: "#2e7d32",
  intermediate: "#1565c0",
  expert: "#212121",
  extreme: "#212121",
  park: "#ef6c00",
  unknown: "#757575",
};

const trailClosedPath =
  "M13 18 18 13 32 27 46 13 51 18 37 32 51 46 46 51 32 37 18 51 13 46 27 32z";

const activityPaths = {
  gondola: liftPaths.gondola,
  chairlift: liftPaths.chairlift,
  tubing: "M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18z M12 7a5 5 0 1 1 0 10 5 5 0 1 1 0-10z",
  snowmobile:
    "M3 14h3l3-5h5l4 4h3l2 3-2 2h-2a3 3 0 0 0-6 0H9a3 3 0 0 0-6 0v-3zm5 4a1.5 1.5 0 1 1 3 0 1.5 1.5 0 1 1-3 0zm8 0a1.5 1.5 0 1 1 3 0 1.5 1.5 0 1 1-3 0z",
  snowshoe:
    "M12 2v20M4.9 4.9l14.2 14.2M2 12h20M4.9 19.1 19.1 4.9M9 3l3 3 3-3M9 21l3-3 3 3M3 9l3 3-3 3M21 9l-3 3 3 3",
  skiing: "M4 3l16 18 2-2L6 2zM20 3 4 19l2 2L22 5zM8 5h4v2H8zM13 16h4v2h-4z",
  golf:
    "M6 2h2v18H6zM8 3h10l-3 4 3 4H8zM17 18a3 3 0 1 0 0 6 3 3 0 1 0 0-6z",
  cycling:
    "M5 14a5 5 0 1 0 0 10 5 5 0 1 0 0-10zm14 0a5 5 0 1 0 0 10 5 5 0 1 0 0-10zM5 18l5-9 5 9H5zm5-9h5l4 9M9 7h3v2H9z",
  water:
    "M2 7c3 0 3-2 6-2s3 2 6 2 3-2 6-2 3 2 4 2v3c-3 0-3-2-6-2s-3 2-6 2-3-2-6-2-3 2-4 2zm0 8c3 0 3-2 6-2s3 2 6 2 3-2 6-2 3 2 4 2v3c-3 0-3-2-6-2s-3 2-6 2-3-2-6-2-3 2-4 2z",
  skating:
    "M4 3h5v9l4 4h7l3 3v3H5l-3-3 5-3-3-4zM7 6h2v3H7z",
  tennis:
    "M7 2a7 7 0 0 0-5 12l4-4 6-6A7 7 0 0 0 7 2zm5 10-4 4 3 3 4-4zm5 5-4 4 2 2 4-4zM14 4l6 6m-8-4 6 6",
  climbing:
    "M2 21 9 8l4 7 3-5 6 11zM15 3a2 2 0 1 0 0 4 2 2 0 1 0 0-4zM13 8l-2 4 4 2 2-3-2-2z",
  zipline:
    "M2 5h20v2H2zM14 8l3 3-2 2-3-3zM14 12l-2 4-3 2-1-2 3-3 1-3zM4 19h16v2H4z",
  coaster:
    "M2 18h20v2H2zM4 17l5-8 4 5 3-7 6 10h-3l-3-5-3 6-4-5-3 4zM7 5h5v3H7z",
  trampoline:
    "M10 2a2 2 0 1 0 0 4 2 2 0 1 0 0-4zM9 7l4 2 2 4-2 1-2-3-3 4 3 2-1 2-5-3 3-5-3-2 1-2 3 2zM3 20h18v2H3z",
  fitness:
    "M3 9h3V6h3v3h6V6h3v3h3v6h-3v3h-3v-3H9v3H6v-3H3z",
  food:
    "M4 2h2v7h2V2h2v7a4 4 0 0 1-3 4v9H5v-9a4 4 0 0 1-3-4V2zm13 0h2v20h-2v-8h-3V7a5 5 0 0 1 3-5z",
  shop:
    "M3 9 5 3h14l2 6v2a3 3 0 0 1-2 3v8H5v-8a3 3 0 0 1-2-3zm4 5v6h4v-6zm6 0v6h4v-6zM7 5 6 8h12l-1-3z",
  ticket:
    "M3 4h18v5a3 3 0 0 0 0 6v5H3v-5a3 3 0 0 0 0-6zm8 2v2h2V6zm0 4v2h2v-2zm0 4v2h2v-2z",
  shuttle:
    "M5 3h14a3 3 0 0 1 3 3v12h-2a3 3 0 0 1-6 0h-4a3 3 0 0 1-6 0H2V6a3 3 0 0 1 3-3zm0 3v6h14V6zm0 12a1 1 0 1 0 2 0 1 1 0 1 0-2 0zm12 0a1 1 0 1 0 2 0 1 1 0 1 0-2 0z",
  fishing:
    "M2 12c4-5 9-7 15-5l4-3v6l-4 2c-6 2-11 0-15-5zm0 0c4 5 9 7 15 5l4 3v-6l-4-2M9 9a1 1 0 1 0 0 2 1 1 0 1 0 0-2z",
  archery:
    "M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20zm0 4a6 6 0 1 1 0 12 6 6 0 1 1 0-12zm0 4a2 2 0 1 0 0 4 2 2 0 1 0 0-4zM12 12l10-8-3 6 3 2z",
  museum:
    "M2 8 12 2l10 6v2H2zm2 4h3v7h2v-7h3v7h2v-7h3v7h2v-7h1v9H3v-9zm-1 11h18v2H3z",
  tour:
    "M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20zm1 3 4 4-5 8-2-6zm-5 6 3 2-1 4-4-3z",
  viewpoint:
    "M3 10 14 6l2 2-4 3 1 2-2 2-3-3-5 2zm12-5 3-3 4 4-3 3zM8 15h12v2H8zm-3 4h16v2H5z",
  mountain:
    "M2 21 9 8l4 7 3-5 6 11zm7-13 3-6 4 8-2 3-3-4z",
  lodging:
    "M3 11 12 3l9 8v10h-6v-6H9v6H3zm8-1h2V8h-2z",
  horse:
    "M4 4h8l4 3 5 1v5l-4 2-2 7h-3l1-7-4-2-2 7H4l2-9-3-3zm3 2v3h4V6z",
  kids:
    "M12 2a5 5 0 1 0 0 10 5 5 0 1 0 0-10zM4 22a8 8 0 0 1 16 0zm15-16h3v2h-3zm-1-3 2-2 1.5 1.5-2 2z",
  arcade:
    "M5 6h14a4 4 0 0 1 4 4v7a3 3 0 0 1-4 3l-4-3H9l-4 3a3 3 0 0 1-4-3v-7a4 4 0 0 1 4-4zm2 3v2H5v2h2v2h2v-2h2v-2H9V9zm8 2a1.5 1.5 0 1 0 0 3 1.5 1.5 0 1 0 0-3zm3-2a1.5 1.5 0 1 0 0 3 1.5 1.5 0 1 0 0-3z",
  art: "m3 17 14-14 4 4L7 21H3zm13-12 3 3M5 15l4 4",
  event:
    "M4 4h3V2h2v2h6V2h2v2h3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zm0 6v10h16V10zm3 2h3v3H7zm6 0h3v3h-3z",
  adventure:
    "M12 2 15 9l7 3-7 3-3 7-3-7-7-3 7-3zM18 2h2v4h-2z",
  general:
    "M12 2 15 9l7 3-7 3-3 7-3-7-7-3 7-3z",
};

const liftColors = {
  chairlift: "#00838f",
  gondola: "#5e35b1",
};

const icons = {};
const iconColors = {};
const closedPath24 =
  "M4 6 6 4l6 6 6-6 2 2-6 6 6 6-2 2-6-6-6 6-2-2 6-6z";
const activityColors = {
  gondola: liftColors.gondola,
  chairlift: liftColors.chairlift,
  tubing: "#00acc1",
  snowmobile: "#546e7a",
  snowshoe: "#43a047",
  skiing: "#1565c0",
  golf: "#43a047",
  cycling: "#00897b",
  water: "#039be5",
  skating: "#00acc1",
  tennis: "#7cb342",
  climbing: "#8d6e63",
  zipline: "#6d4c41",
  coaster: "#fb8c00",
  trampoline: "#8e24aa",
  fitness: "#e53935",
  food: "#8d6e63",
  shop: "#5e35b1",
  ticket: "#546e7a",
  shuttle: "#37474f",
  fishing: "#039be5",
  archery: "#795548",
  museum: "#6d4c41",
  tour: "#ef6c00",
  viewpoint: "#00acc1",
  mountain: "#388e3c",
  lodging: "#795548",
  horse: "#6d4c41",
  kids: "#ec407a",
  arcade: "#7e57c2",
  event: "#f9a825",
  art: "#8e24aa",
  adventure: "#fb8c00",
  general: "#607d8b",
};

const registerStatusIcons = (
  name,
  path,
  color,
  viewBox,
  closedPath = closedPath24,
) => {
  icons[`${name}-open`] = { path, viewBox };
  icons[`${name}-closed`] = { path, secondaryPath: closedPath, viewBox };
  iconColors[`${name}-open`] = color;
  iconColors[`${name}-closed`] = color;
};

icons.lift = {
  path: liftPaths.chairlift,
  viewBox: "0 0 24 24",
};
iconColors.lift = liftColors.chairlift;

for (const [lift, path] of Object.entries(liftPaths)) {
  registerStatusIcons(lift, path, liftColors[lift], "0 0 24 24");
}

for (const [difficulty, path] of Object.entries(trailDifficultyPaths)) {
  registerStatusIcons(
    `trail-${difficulty}`,
    path,
    trailDifficultyColors[difficulty],
    "0 0 64 64",
    trailClosedPath,
  );
}

for (const [activity, path] of Object.entries(activityPaths)) {
  registerStatusIcons(
    `activity-${activity}`,
    path,
    activityColors[activity],
    "0 0 24 24",
  );
}

const iconStyleProperties = [
  "--icon-primary-color",
  "--icon-secondary-color",
  "--icon-secondary-opactity",
];
const originalIconStyles = new WeakMap();

const restoreIconStyles = (iconElement, properties = iconStyleProperties) => {
  const originalStyles = originalIconStyles.get(iconElement);
  if (!originalStyles) {
    return;
  }
  for (const property of properties) {
    const original = originalStyles.get(property);
    if (original.value) {
      iconElement.style.setProperty(property, original.value, original.priority);
    } else {
      iconElement.style.removeProperty(property);
    }
  }
};

const styleCustomIcon = (iconElement) => {
  const iconName = iconElement.icon?.startsWith("mtnpowder:")
    ? iconElement.icon.slice("mtnpowder:".length)
    : undefined;
  const color = iconColors[iconName];
  if (!color) {
    restoreIconStyles(iconElement);
    originalIconStyles.delete(iconElement);
    return;
  }

  if (!originalIconStyles.has(iconElement)) {
    originalIconStyles.set(
      iconElement,
      new Map(
        iconStyleProperties.map((property) => [
          property,
          {
            value: iconElement.style.getPropertyValue(property),
            priority: iconElement.style.getPropertyPriority(property),
          },
        ]),
      ),
    );
  }

  iconElement.style.setProperty("--icon-primary-color", color);
  if (iconName.endsWith("-closed")) {
    iconElement.style.setProperty("--icon-secondary-color", "#c62828");
    iconElement.style.setProperty("--icon-secondary-opactity", "1");
  } else {
    restoreIconStyles(iconElement, [
      "--icon-secondary-color",
      "--icon-secondary-opactity",
    ]);
  }
};

const getIcon = async (name) => {
  const icon = icons[name];
  if (!icon) {
    throw new Error(`Unknown MtnPowder icon: ${name}`);
  }
  return icon;
};

window.customIcons ??= {};
window.customIcons.mtnpowder = {
  getIcon,
  getIconList: async () => Object.keys(icons).map((name) => ({ name })),
};
window.customIconsets ??= {};
window.customIconsets.mtnpowder = getIcon;

const refreshCustomIcons = (root) => {
  for (const iconElement of root.querySelectorAll("ha-icon")) {
    styleCustomIcon(iconElement);
    if (iconElement.icon?.startsWith("mtnpowder:")) {
      const icon = iconElement.icon;
      iconElement.icon = "";
      iconElement.icon = icon;
    }
  }

  for (const element of root.querySelectorAll("*")) {
    if (element.shadowRoot) {
      refreshCustomIcons(element.shadowRoot);
    }
  }
};

const refreshRenderedIcons = () => refreshCustomIcons(document);

refreshRenderedIcons();
for (const delay of [200, 600, 1500, 3500]) {
  setTimeout(refreshRenderedIcons, delay);
}
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    refreshRenderedIcons();
  }
});
