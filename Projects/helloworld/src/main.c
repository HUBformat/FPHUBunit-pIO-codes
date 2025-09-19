#if defined(D_NEXYS_A7)
   #include <bsp_printf.h>
   #include <bsp_mem_map.h>
   #include <bsp_version.h>
#else
   PRE_COMPILED_MSG("no platform was defined")
#endif
#include <psp_api.h>

int main() {

   float x = 3.14159265;
   float y = 2.31123123;
   float res = x + y;

   /* Initialize Uart */
   uartInit();

   printfNexys("%.6f", res);
   
   
   return 0;
}

