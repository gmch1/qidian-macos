// pag_stub.m — neutralize Tencent libpag OpenGLES rendering on Mac Catalyst.
// libpag calls glGetString() inside pag::PAGSurface::createContext() on background threads;
// under Catalyst without an active EAGL/CGL context, libGL dereferences NULL (+0x3b0) and crashes (SIGSEGV).

#import <Foundation/Foundation.h>
#import <objc/runtime.h>

static BOOL hook_return_no(id self, SEL _cmd) { return NO; }
static BOOL hook_return_no_arg(id self, SEL _cmd, BOOL arg) { return NO; }
static void hook_noop(id self, SEL _cmd) {}

static void replace_if_exists(Class cls, SEL sel, IMP imp) {
    if (!cls) return;
    Method m = class_getInstanceMethod(cls, sel);
    if (m) method_setImplementation(m, imp);
}

static BOOL s_installed = NO;

static void install_pag_stub(void) {
    if (s_installed) return;
    Class pagView = objc_getClass("PAGView");
    Class pagPlayer = objc_getClass("PAGPlayer");
    if (!pagView && !pagPlayer) return;
    s_installed = YES;

    if (pagView) {
        replace_if_exists(pagView, sel_registerName("flush"), (IMP)hook_return_no);
        replace_if_exists(pagView, sel_registerName("flush:"), (IMP)hook_return_no_arg);
        replace_if_exists(pagView, sel_registerName("updateView"), (IMP)hook_noop);
        replace_if_exists(pagView, sel_registerName("updateViewAsync"), (IMP)hook_noop);
        replace_if_exists(pagView, sel_registerName("play"), (IMP)hook_noop);
    }

    const char *players[] = {"PAGPlayer", "PAGPlayerImpl", "PAGRenderer", "PAGRendererImpl"};
    for (size_t i = 0; i < sizeof(players) / sizeof(players[0]); i++) {
        Class cls = objc_getClass(players[i]);
        replace_if_exists(cls, sel_registerName("flush"), (IMP)hook_return_no);
        replace_if_exists(cls, sel_registerName("draw"), (IMP)hook_noop);
    }

    NSLog(@"[ipa2mac] pag_stub: disabled libpag OpenGLES rendering");
}

__attribute__((constructor))
static void init_pag_stub(void) {
    install_pag_stub();
    dispatch_async(dispatch_get_main_queue(), ^{
        install_pag_stub();
    });
}
