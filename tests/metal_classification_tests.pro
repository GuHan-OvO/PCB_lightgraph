QT += core gui testlib opengl
CONFIG += console testcase c++17
TEMPLATE = app
TARGET = metal_classification_tests

INCLUDEPATH += ..

SOURCES += \
    tst_metal_classification.cpp \
    ../imageprocessor.cpp \
    ../speckfilter.cpp \
    ../gpurenderbackend.cpp \
    ../regionmodel.cpp

HEADERS += \
    ../imageprocessor.h \
    ../speckfilter.h \
    ../gpurenderbackend.h \
    ../regionmodel.h \
    ../ledstrip.h
