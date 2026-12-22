/* Monotonic clock in nanoseconds (the OCaml standard library has no ns clock).
   On macOS clock_gettime(CLOCK_MONOTONIC) only ticks in whole microseconds, so use the
   nanosecond uptime clock there. */
#include <time.h>
#include <caml/mlvalues.h>

intnat support_now_ns(value unit) {
#ifdef __APPLE__
  return (intnat)clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
#else
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return (intnat)ts.tv_sec * 1000000000 + (intnat)ts.tv_nsec;
#endif
}

value support_now_ns_byte(value unit) { return Val_long(support_now_ns(unit)); }
