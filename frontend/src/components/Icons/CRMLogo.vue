<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 120 104"
    fill="none"
    aria-label="DoubleT CRM"
  >
    <defs>
      <linearGradient id="dt-t-left" x1="8" y1="8" x2="58" y2="96" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#0B1A5C" />
        <stop offset="68%" stop-color="#1A39A8" />
        <stop offset="100%" stop-color="#2F5BFF" />
      </linearGradient>
      <linearGradient id="dt-t-right" x1="60" y1="84" x2="112" y2="12" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#2F5BFF" />
        <stop offset="52%" stop-color="#8FD938" />
        <stop offset="100%" stop-color="#D4F53C" />
      </linearGradient>
      <linearGradient id="dt-link-lime" x1="46" y1="92" x2="66" y2="44" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#0B1A5C" />
        <stop offset="45%" stop-color="#8FD938" />
        <stop offset="100%" stop-color="#D4F53C" />
      </linearGradient>
    </defs>
    <!-- Chữ T trái (Navy -> Royal) -->
    <path d="M10 10H56V22H44V94H28V30H10V10Z" fill="url(#dt-t-left)" />
    <!-- Khớp móc dưới màu Lime tạo hiệu ứng lồng dây -->
    <path
      d="M44 58C44 47 52 40 61 40C65 40 68 41.5 70 43.5V54C68 51.5 65 50 61 50C56 50 53 53.5 53 59V94H44V58Z"
      fill="url(#dt-link-lime)"
    />
    <!-- Chữ T phải & vòm móc trên (Royal -> Lime) -->
    <path
      d="M110 10H68C55 10 47 18 47 31V47C50 43 54 40 57 39V31C57 24 61 20 68 20H100V30H80V94H64V69C68 68 72 64 72 56V32C72 28 70 25 66 24C71 22 76 26 76 33V56C76 69 68 76 58 76C55 76 52 75 50 74V63C52 65 55 66 58 66C63 66 66 62.5 66 56V34C66 28 63 25 58 25V20H110V10Z"
      fill="url(#dt-t-right)"
    />
    <path d="M80 30H110V38H90V94H64V84H80V30Z" fill="url(#dt-t-right)" opacity="0.92" />
  </svg>
</template>
