#pragma once
#include <stdint.h>

struct bundled_app {
  const char *file;
  const char *label;
  uint64_t bytes;
};

#define BUNDLED_APP_COUNT 0
#define BUNDLED_APP_BYTES 0ULL

static const struct bundled_app bundled_apps[1] = {
  { "", "", 0ULL }
};
