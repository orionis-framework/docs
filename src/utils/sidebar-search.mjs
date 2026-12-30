export function sidebarSearchText(label, id = '') {
  const text = id ? `${label}\n${id}\n${id.replaceAll('-', ' ')}` : label;
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLocaleLowerCase();
}
