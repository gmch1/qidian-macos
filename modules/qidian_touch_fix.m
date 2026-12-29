// qidian_touch_fix.m — resolve Mac Catalyst pointer/text-selection gesture conflicts on the
// UITextField container inside QDPageContentMainbodyView / QDPageView.
//
// On Mac Catalyst, UITextField automatically attaches desktop text/pointer recognizers
// (UITextMultiTapRecognizer, _UIDragLiftPointerGestureRecognizer,
// _UIPointerInteractionPressGestureRecognizer) that intercept touches and stall in
// Began/Changed state, preventing QDReaderGestureRecognizerView.tapPage: from receiving taps.
// This module only disables those conflicting Catalyst gesture recognizers without modifying
// isSecureTextEntry or any other view properties.

#import <Foundation/Foundation.h>
#import <objc/message.h>
#import <objc/runtime.h>

static BOOL is_reader_container_textfield(id view) {
    if (!view) return NO;
    Class tfCls = objc_getClass("UITextField");
    if (!tfCls || ![view isKindOfClass:tfCls]) return NO;
    id cur = ((id (*)(id, SEL))objc_msgSend)(view, sel_registerName("superview"));
    for (int i = 0; cur && i < 4; i++) {
        NSString *cls = NSStringFromClass([cur class]);
        if ([cls isEqualToString:@"QDPageContentMainbodyView"] || [cls isEqualToString:@"QDPageView"]) {
            return YES;
        }
        cur = ((id (*)(id, SEL))objc_msgSend)(cur, sel_registerName("superview"));
    }
    return NO;
}

static BOOL is_conflicting_catalyst_gesture(id gr) {
    if (!gr) return NO;
    NSString *cls = NSStringFromClass([gr class]);
    return [cls isEqualToString:@"UITextMultiTapRecognizer"] ||
           [cls isEqualToString:@"_UIDragLiftPointerGestureRecognizer"] ||
           [cls isEqualToString:@"_UIPointerInteractionPressGestureRecognizer"];
}

static void disable_conflicting_gestures(id tf) {
    if (!is_reader_container_textfield(tf)) return;
    NSArray *grs = ((id (*)(id, SEL))objc_msgSend)(tf, sel_registerName("gestureRecognizers"));
    for (id g in grs) {
        if (is_conflicting_catalyst_gesture(g)) {
            ((void (*)(id, SEL, BOOL))objc_msgSend)(g, sel_registerName("setEnabled:"), NO);
        }
    }
}

static void (*orig_addGestureRecognizer)(id, SEL, id) = NULL;
static void (*orig_didMoveToSuperview)(id, SEL) = NULL;
static void (*orig_didMoveToWindow)(id, SEL) = NULL;

static void hook_addGestureRecognizer(id self, SEL _cmd, id gr) {
    if (orig_addGestureRecognizer) orig_addGestureRecognizer(self, _cmd, gr);
    if (is_conflicting_catalyst_gesture(gr) && is_reader_container_textfield(self)) {
        ((void (*)(id, SEL, BOOL))objc_msgSend)(gr, sel_registerName("setEnabled:"), NO);
    }
}

static void hook_didMoveToSuperview(id self, SEL _cmd) {
    if (orig_didMoveToSuperview) orig_didMoveToSuperview(self, _cmd);
    disable_conflicting_gestures(self);
}

static void hook_didMoveToWindow(id self, SEL _cmd) {
    if (orig_didMoveToWindow) orig_didMoveToWindow(self, _cmd);
    disable_conflicting_gestures(self);
}

__attribute__((constructor))
static void init_qidian_touch_fix(void) {
    Class viewCls = objc_getClass("UIView");
    if (viewCls) {
        Method m = class_getInstanceMethod(viewCls, sel_registerName("addGestureRecognizer:"));
        if (m) {
            orig_addGestureRecognizer = (void (*)(id, SEL, id))method_getImplementation(m);
            method_setImplementation(m, (IMP)hook_addGestureRecognizer);
        }
    }

    Class tfCls = objc_getClass("UITextField");
    if (tfCls) {
        Method m1 = class_getInstanceMethod(tfCls, sel_registerName("didMoveToSuperview"));
        if (m1) {
            orig_didMoveToSuperview = (void (*)(id, SEL))method_getImplementation(m1);
            method_setImplementation(m1, (IMP)hook_didMoveToSuperview);
        }
        Method m2 = class_getInstanceMethod(tfCls, sel_registerName("didMoveToWindow"));
        if (m2) {
            orig_didMoveToWindow = (void (*)(id, SEL))method_getImplementation(m2);
            method_setImplementation(m2, (IMP)hook_didMoveToWindow);
        }
    }

    NSLog(@"[ipa2mac] qidian_touch_fix: resolving Catalyst pointer/text gesture conflicts in reader container");
}
