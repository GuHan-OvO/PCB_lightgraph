#include <QtTest>
#include <QColor>
#include <QString>
#include "imageprocessor.h"
#include "regionmodel.h"

// 喷锡（HASL）模式的金属判定回归。
// 旧实现 `saturation < 40 || hue ∈ (160, 260)` 会把明亮的蓝/青/紫插画像素当作银色焊锡。
class MetalClassificationTests : public QObject {
    Q_OBJECT
private slots:
    void haslDoesNotTreatSaturatedColorsAsMetal();
    void haslStillAcceptsSilverGray();
    void haslRespectsThresholdAndDisableSwitch();
};

static const QString kHasl = QStringLiteral("喷锡 (银色)");

void MetalClassificationTests::haslDoesNotTreatSaturatedColorsAsMetal()
{
    const int goldThresh = 60;
    // 三个颜色都必须明亮（value > goldThresh）且高饱和；旧实现仅凭色相就会误判。
    const QColor blue(0x00, 0x32, 0x96);    // 蓝，hue≈220
    const QColor cyan(0x00, 0xC8, 0xD2);    // 青，hue≈184
    const QColor violet(0x3F, 0x00, 0xFF);  // 蓝紫，hue≈255
    for (const QColor &c : {blue, cyan, violet}) {
        QVERIFY2(c.saturation() >= 40, "precondition: color must be saturated");
        QVERIFY2(c.value() > goldThresh, "precondition: color must be brighter than threshold");
        QVERIFY2(c.hue() > 160 && c.hue() < 260, "precondition: old hue window must match");
        QVERIFY2(!ImageProcessor::isMetal(c, kHasl, goldThresh),
                 "saturated colored artwork must not be classified as exposed HASL metal");
    }
}

void MetalClassificationTests::haslStillAcceptsSilverGray()
{
    const QColor silver(0xC0, 0xC4, 0xC8);  // 低饱和亮银灰
    const QColor darkGray(0x30, 0x30, 0x30); // 低饱和但亮度不足
    QVERIFY(silver.saturation() < 40);
    QVERIFY(ImageProcessor::isMetal(silver, kHasl, 60));
    QVERIFY(!ImageProcessor::isMetal(darkGray, kHasl, 60));
}

void MetalClassificationTests::haslRespectsThresholdAndDisableSwitch()
{
    const QColor blue(0x00, 0x32, 0x96);
    const QColor silver(0xC0, 0xC4, 0xC8);
    // 阈值拖到 -1：整片按金属；拖到最右禁用档：全部不按金属。
    QVERIFY(ImageProcessor::isMetal(blue, kHasl, -1));
    QVERIFY(!ImageProcessor::isMetal(silver, kHasl, Regions::NoMetalThreshold));
}

QTEST_MAIN(MetalClassificationTests)
#include "tst_metal_classification.moc"
